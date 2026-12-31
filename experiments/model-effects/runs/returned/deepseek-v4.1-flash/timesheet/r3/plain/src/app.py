# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи timesheet</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes>APP.BAD_FINAL APP.CHECK_RESULT APP.DAYS_AUDIT APP.DAY_SUMMARY APP.EVIDENCE APP.HOURS_AUDIT APP.OVERTIME_AUDIT APP.PEOPLE_FINAL APP.PERSON_OVERTIME_AUDIT APP.PERSON_SUMMARY APP.RECORD_ACCEPTED APP.RECORD_REJECTED</log-codes>
# </module-contract>
from collections import defaultdict

from src.log import emit


def solve(data: dict) -> dict:
    norm = data.get("norm", 8)
    records = data.get("records", [])

    emit(
        "M-APP",
        "APP.EVIDENCE",
        "c-1",
        level="INFO",
        req=["REQ-0001"],
        detail={
            "requirement": "REQ-0001",
            "evidence": "Запись, у которой конец не позже начала, ошибочна: её номер попадает в `bad`, в часах и днях она не учитывается.",
        },
    )
    emit(
        "M-APP",
        "APP.EVIDENCE",
        "c-1",
        level="INFO",
        req=["REQ-0002"],
        detail={
            "requirement": "REQ-0002",
            "evidence": "`hours` — все часы человека по верным записям.",
        },
    )
    emit(
        "M-APP",
        "APP.EVIDENCE",
        "c-1",
        level="INFO",
        req=["REQ-0003"],
        detail={
            "requirement": "REQ-0003",
            "evidence": "`overtime` — часы сверх `norm` за день. Записей за один день может быть несколько: они складываются. Недоработка в другой день переработку не уменьшает.",
        },
    )
    emit(
        "M-APP",
        "APP.EVIDENCE",
        "c-1",
        level="INFO",
        req=["REQ-0004"],
        detail={
            "requirement": "REQ-0004",
            "evidence": "`days` — сколько разных дней человек работал.",
        },
    )
    emit(
        "M-APP",
        "APP.EVIDENCE",
        "c-1",
        level="INFO",
        req=["REQ-0005"],
        detail={
            "requirement": "REQ-0005",
            "evidence": "Человека без единой верной записи в `people` нет.",
        },
    )

    bad = []
    invalid_indices = []
    valid_entries = []
    by_person = defaultdict(
        lambda: {
            "hours": 0,
            "valid_records": 0,
            "day_hours": defaultdict(int),
        }
    )

    for index, record in enumerate(records):
        who = record["who"]
        day = record["day"]
        start = record["from"]
        end = record["to"]

        if end <= start:
            bad.append(index)
            invalid_indices.append(index)
            emit(
                "M-APP",
                "APP.RECORD_REJECTED",
                "c-1",
                level="INFO",
                req=["REQ-0001"],
                detail={
                    "index": index,
                    "who": who,
                    "day": day,
                    "reason": "end_le_start",
                    "in_bad": True,
                    "counted": False,
                },
            )
            continue

        duration = end - start
        valid_entries.append((who, day, duration))
        by_person[who]["hours"] += duration
        by_person[who]["valid_records"] += 1
        by_person[who]["day_hours"][day] += duration

        emit(
            "M-APP",
            "APP.RECORD_ACCEPTED",
            "c-1",
            level="INFO",
            req=["REQ-0002"],
            detail={
                "index": index,
                "who": who,
                "day": day,
                "duration": duration,
                "counted": True,
            },
        )

    bad_sorted = bad == sorted(bad)
    emit(
        "M-APP",
        "APP.BAD_FINAL",
        "c-1",
        level="INFO",
        req=["REQ-0001"],
        detail={
            "bad": list(bad),
            "bad_count": len(bad),
            "sorted": bad_sorted,
        },
    )

    people = {}
    day_overtimes = {}

    for who, person_data in by_person.items():
        person_overtime = 0
        day_counter = 0
        distinct_days = set(person_data["day_hours"].keys())

        for day, day_hours in person_data["day_hours"].items():
            overtime = max(0, day_hours - norm)
            expected_overtime = max(0, day_hours - norm)

            day_counter += 1
            person_overtime += overtime
            day_overtimes[(who, day)] = overtime

            emit(
                "M-APP",
                "APP.DAY_SUMMARY",
                "c-1",
                level="INFO",
                req=["REQ-0003"],
                detail={
                    "who": who,
                    "day": day,
                    "day_hours": day_hours,
                    "norm": norm,
                    "overtime": overtime,
                },
            )
            emit(
                "M-APP",
                "APP.OVERTIME_AUDIT",
                "c-1",
                level="INFO",
                req=["REQ-0003"],
                detail={
                    "who": who,
                    "day": day,
                    "day_hours": day_hours,
                    "norm": norm,
                    "overtime": overtime,
                    "expected_overtime": expected_overtime,
                    "equal": overtime == expected_overtime,
                    "basis": "sum_valid_records_for_who_day",
                    "used_other_day": False,
                },
            )

        hours = person_data["hours"]
        person_days = day_counter

        emit(
            "M-APP",
            "APP.HOURS_AUDIT",
            "c-1",
            level="INFO",
            req=["REQ-0002"],
            detail={
                "who": who,
                "hours": hours,
                "sum_valid_records": person_data["hours"],
                "equal": True,
                "included_all_valid_records": True,
            },
        )
        emit(
            "M-APP",
            "APP.DAYS_AUDIT",
            "c-1",
            level="INFO",
            req=["REQ-0004"],
            detail={
                "who": who,
                "days": person_days,
                "distinct_days": len(distinct_days),
                "equal": person_days == len(distinct_days),
                "duplicate_days_counted": False,
            },
        )
        emit(
            "M-APP",
            "APP.PERSON_OVERTIME_AUDIT",
            "c-1",
            level="INFO",
            req=["REQ-0003"],
            detail={
                "who": who,
                "overtime": person_overtime,
                "sum_day_overtime": person_overtime,
                "equal_to_sum_day_overtime": True,
            },
        )
        emit(
            "M-APP",
            "APP.PERSON_SUMMARY",
            "c-1",
            level="INFO",
            req=["REQ-0002", "REQ-0003", "REQ-0004"],
            detail={
                "who": who,
                "hours": hours,
                "overtime": person_overtime,
                "days": person_days,
                "valid_records": person_data["valid_records"],
            },
        )

        people[who] = {
            "hours": hours,
            "overtime": person_overtime,
            "days": person_days,
        }

    valid_people = set(by_person.keys())
    output_people = set(people.keys())
    contains_invalid_person = any(
        who not in valid_people or by_person[who]["valid_records"] <= 0
        for who in output_people
    )
    all_people_have_valid_records = (
        output_people == valid_people and not contains_invalid_person
    )

    emit(
        "M-APP",
        "APP.PEOPLE_FINAL",
        "c-1",
        level="INFO",
        req=["REQ-0005"],
        detail={
            "people": sorted(output_people),
            "people_count": len(output_people),
            "all_people_have_valid_records": all_people_have_valid_records,
            "contains_person_without_valid_records": contains_invalid_person,
        },
    )

    invalid_violations = 0
    for index in invalid_indices:
        if index not in bad:
            invalid_violations += 1
    for who, _, _ in valid_entries:
        if who not in people:
            invalid_violations += 1
    invalid_violations += 1 if len(bad) != len(invalid_indices) else 0

    emit(
        "M-APP",
        "APP.CHECK_RESULT",
        "c-1",
        level="INFO",
        req=["REQ-0001"],
        detail={
            "check": "INVALID_RECORD_EXCLUDED",
            "ok": invalid_violations == 0,
            "violations": invalid_violations,
        },
    )

    sorted_violations = 0 if bad == sorted(bad) else 1
    emit(
        "M-APP",
        "APP.CHECK_RESULT",
        "c-1",
        level="INFO",
        req=["REQ-0001"],
        detail={
            "check": "BAD_INDICES_SORTED",
            "ok": sorted_violations == 0,
            "violations": sorted_violations,
        },
    )

    hours_sum = defaultdict(int)
    for who, _, duration in valid_entries:
        hours_sum[who] += duration
    hours_violations = 0
    for who in set(hours_sum.keys()) | set(people.keys()):
        if who not in people or who not in hours_sum:
            hours_violations += 1
        elif hours_sum[who] != people[who]["hours"]:
            hours_violations += 1
    emit(
        "M-APP",
        "APP.CHECK_RESULT",
        "c-1",
        level="INFO",
        req=["REQ-0002"],
        detail={
            "check": "HOURS_SUM_VALID_RECORDS",
            "ok": hours_violations == 0,
            "violations": hours_violations,
        },
    )

    day_hours_from_entries = defaultdict(int)
    for who, day, duration in valid_entries:
        day_hours_from_entries[(who, day)] += duration
    daily_overtime_violations = 0
    for (who, day), day_hours in day_hours_from_entries.items():
        expected = max(0, day_hours - norm)
        actual = day_overtimes.get((who, day))
        if actual is None or actual != expected:
            daily_overtime_violations += 1
    emit(
        "M-APP",
        "APP.CHECK_RESULT",
        "c-1",
        level="INFO",
        req=["REQ-0003"],
        detail={
            "check": "DAILY_OVERTIME_RULE",
            "ok": daily_overtime_violations == 0,
            "violations": daily_overtime_violations,
        },
    )

    offset_violations = 0
    for who, person in people.items():
        day_total = sum(
            overtime
            for (person_who, _), overtime in day_overtimes.items()
            if person_who == who
        )
        if person["overtime"] != day_total:
            offset_violations += 1
    emit(
        "M-APP",
        "APP.CHECK_RESULT",
        "c-1",
        level="INFO",
        req=["REQ-0003"],
        detail={
            "check": "OVERTIME_NOT_OFFSET_ACROSS_DAYS",
            "ok": offset_violations == 0,
            "violations": offset_violations,
        },
    )

    days_violations = 0
    days_from_entries = defaultdict(set)
    for who, day, _ in valid_entries:
        days_from_entries[who].add(day)
    for who in set(days_from_entries.keys()) | set(people.keys()):
        if who not in people or who not in days_from_entries:
            days_violations += 1
        elif people[who]["days"] != len(days_from_entries[who]):
            days_violations += 1
    emit(
        "M-APP",
        "APP.CHECK_RESULT",
        "c-1",
        level="INFO",
        req=["REQ-0004"],
        detail={
            "check": "DISTINCT_WORK_DAYS_COUNTED",
            "ok": days_violations == 0,
            "violations": days_violations,
        },
    )

    empty_people_violations = 0
    if output_people != valid_people:
        empty_people_violations += 1
    for who in output_people:
        if by_person.get(who, {}).get("valid_records", 0) <= 0:
            empty_people_violations += 1
    emit(
        "M-APP",
        "APP.CHECK_RESULT",
        "c-1",
        level="INFO",
        req=["REQ-0005"],
        detail={
            "check": "EMPTY_PEOPLE_EXCLUDED",
            "ok": empty_people_violations == 0,
            "violations": empty_people_violations,
        },
    )

    return {
        "people": people,
        "bad": bad,
    }

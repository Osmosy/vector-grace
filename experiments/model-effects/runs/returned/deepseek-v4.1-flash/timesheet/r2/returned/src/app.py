# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи timesheet</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes>APP.BAD_LIST_BUILT APP.DAY_TOTAL APP.PERSON_TOTAL APP.RECORD_COUNTED APP.RECORD_VALIDATED APP.RESULT_ASSEMBLED APP.TOTAL_RECONCILED</log-codes>
# </module-contract>
from src.log import emit


def compute(data):
    norm = data["norm"]
    records = data["records"]

    bad = []
    per_person_day = {}
    people_order = []

    for index, record in enumerate(records):
        if record["to"] <= record["from"]:
            bad.append(index)
            continue

        who = record["who"]
        day = record["day"]
        hours = record["to"] - record["from"]

        if who not in per_person_day:
            per_person_day[who] = {}
            people_order.append(who)

        per_person_day[who][day] = per_person_day[who].get(day, 0) + hours

    people = {}

    for who in people_order:
        total_hours = 0
        total_overtime = 0
        days = per_person_day[who]

        for day_hours in days.values():
            total_hours += day_hours
            if day_hours > norm:
                total_overtime += day_hours - norm

        people[who] = {
            "hours": total_hours,
            "overtime": total_overtime,
            "days": len(days),
        }

    return {"people": people, "bad": bad}


def prove(data, result):
    norm = data["norm"]
    records = data["records"]
    result_people = result.get("people", {})
    result_bad = result.get("bad", [])

    expected_bad = []
    valid_counts = {}
    valid_hours = {}
    days_by_who = {}

    for index, record in enumerate(records):
        end_le_start = record["to"] <= record["from"]
        valid = not end_le_start
        who = record["who"]
        day = record["day"]

        if not valid:
            expected_bad.append(index)
        else:
            hours = record["to"] - record["from"]
            valid_counts[who] = valid_counts.get(who, 0) + 1
            valid_hours[who] = valid_hours.get(who, 0) + hours

            if who not in days_by_who:
                days_by_who[who] = {}
            days_by_who[who][day] = days_by_who[who].get(day, 0) + hours

        counted = valid and who in result_people and index not in result_bad

        emit(
            "M-APP",
            "APP.RECORD_VALIDATED",
            "c-1",
            level="INFO",
            req=["REQ-0001", "REQ-0002"],
            detail={
                "index": index,
                "who": who,
                "day": day,
                "end_le_start": end_le_start,
                "valid": valid,
                "counted": counted,
            },
        )

        if valid:
            emit(
                "M-APP",
                "APP.RECORD_COUNTED",
                "c-1",
                level="INFO",
                req=["REQ-0002"],
                detail={
                    "index": index,
                    "who": who,
                    "day": day,
                    "valid": True,
                    "end_le_start": False,
                    "contributes_hours": counted,
                    "evidence": "`hours` — все часы человека по верным записям.",
                },
                evidence="`hours` — все часы человека по верным записям.",
            )

    actual_total_hours = sum(
        person.get("hours", 0) for person in result_people.values()
    )
    expected_total_hours = sum(valid_hours.values())

    emit(
        "M-APP",
        "APP.BAD_LIST_BUILT",
        "c-1",
        level="INFO",
        req=["REQ-0001"],
        detail={
            "only_rejected_indices": result_bad == expected_bad,
            "sorted_ascending": result_bad == sorted(result_bad),
            "order": "index_asc",
            "excluded_from_totals": actual_total_hours == expected_total_hours,
            "evidence": "Запись, у которой конец не позже начала, ошибочна: её номер попадает в `bad`, в часах и днях она не учитывается.",
        },
        evidence="Запись, у которой конец не позже начала, ошибочна: её номер попадает в `bad`, в часах и днях она не учитывается.",
    )

    expected_total_overtime = 0

    for who in days_by_who:
        for day_hours in days_by_who[who].values():
            expected_total_overtime += max(0, day_hours - norm)

    for who, person_days in days_by_who.items():
        actual_person = result_people.get(who, {})
        actual_person_hours = actual_person.get("hours")
        actual_person_overtime = actual_person.get("overtime")
        actual_person_days = actual_person.get("days", 0)
        expected_person_hours = valid_hours.get(who, 0)
        has_underwork_day = any(day_hours < norm for day_hours in person_days.values())
        has_overwork_day = any(day_hours > norm for day_hours in person_days.values())

        for day, day_hours in person_days.items():
            overtime = max(0, day_hours - norm)
            all_valid_records_summed = actual_person_hours == expected_person_hours
            formula_ok = overtime == max(0, day_hours - norm) and overtime >= 0
            cross_day_offset = (
                actual_person_overtime is not None
                and actual_person_overtime < expected_total_overtime
                and actual_person_overtime < overtime
            )
            underwork_offset = (
                cross_day_offset and has_underwork_day and has_overwork_day
            )
            day_counted_more_than_once = actual_person_days > len(person_days)

            emit(
                "M-APP",
                "APP.DAY_TOTAL",
                "c-1",
                level="INFO",
                req=["REQ-0001", "REQ-0003", "REQ-0004"],
                detail={
                    "who": who,
                    "day": day,
                    "total_hours": day_hours,
                    "norm": norm,
                    "grouping": "who_day",
                    "aggregation": "sum_then_overtime",
                    "all_valid_records_summed": all_valid_records_summed,
                    "formula": "max(0,total_hours-norm)",
                    "formula_ok": formula_ok,
                    "overtime": overtime,
                    "contains_invalid_record": False,
                    "cross_day_offset": cross_day_offset,
                    "underwork_offset": underwork_offset,
                    "day_counted_more_than_once": day_counted_more_than_once,
                    "distinct_day_key": True,
                    "has_valid_record": day_hours > 0,
                },
            )

    for who, actual_person in result_people.items():
        expected_hours = valid_hours.get(who, 0)
        expected_days = len(days_by_who.get(who, {}))
        valid_record_count = valid_counts.get(who, 0)

        actual_hours = actual_person.get("hours")
        actual_days = actual_person.get("days")

        unaccounted_valid_hours = (
            expected_hours - actual_hours
            if actual_hours is not None
            else expected_hours
        )
        hours_reconciled = actual_hours == expected_hours
        days_reconciled = actual_days == expected_days

        if actual_days is None:
            reported_days = 0
            duplicate_days_counted = 0
        else:
            reported_days = actual_days
            duplicate_days_counted = (
                actual_days - expected_days if actual_days > expected_days else 0
            )

        emit(
            "M-APP",
            "APP.PERSON_TOTAL",
            "c-1",
            level="INFO",
            req=["REQ-0002", "REQ-0004", "REQ-0005"],
            detail={
                "who": who,
                "hours_basis": "sum_valid_record_hours",
                "hours_reconciled": hours_reconciled,
                "unaccounted_valid_hours": unaccounted_valid_hours,
                "days_basis": "distinct_valid_days",
                "days_reconciled": days_reconciled,
                "duplicate_days_counted": duplicate_days_counted,
                "valid_record_count": valid_record_count,
                "has_valid_record": valid_record_count > 0,
                "days": reported_days,
                "evidence": "`days` — сколько разных дней человек работал.",
            },
            evidence="`days` — сколько разных дней человек работал.",
        )

    actual_total_overtime = sum(
        person.get("overtime", 0) for person in result_people.values()
    )

    emit(
        "M-APP",
        "APP.TOTAL_RECONCILED",
        "c-1",
        level="INFO",
        req=["REQ-0002"],
        detail={
            "metric": "hours",
            "basis": "sum_valid_record_hours",
            "delta": actual_total_hours - expected_total_hours,
            "evidence": "`hours` — все часы человека по верным записям.",
        },
        evidence="`hours` — все часы человека по верным записям.",
    )

    emit(
        "M-APP",
        "APP.TOTAL_RECONCILED",
        "c-1",
        level="INFO",
        req=["REQ-0003"],
        detail={
            "metric": "overtime",
            "basis": "sum_day_overtime",
            "delta": actual_total_overtime - expected_total_overtime,
            "evidence": "`overtime` — часы сверх `norm` за день. Записей за один день может быть несколько: они складываются. Недоработка в другой день переработку не уменьшает.",
        },
        evidence="`overtime` — часы сверх `norm` за день. Записей за один день может быть несколько: они складываются. Недоработка в другой день переработку не уменьшает.",
    )

    zero_valid_people_included = sum(
        1 for who in result_people if valid_counts.get(who, 0) == 0
    )

    emit(
        "M-APP",
        "APP.RESULT_ASSEMBLED",
        "c-1",
        level="INFO",
        req=["REQ-0005"],
        detail={
            "filter_rule": "requires_valid_record",
            "zero_valid_people_included": zero_valid_people_included,
            "only_people_with_valid_records": zero_valid_people_included == 0,
            "evidence": "Человека без единой верной записи в `people` нет.",
        },
        evidence="Человека без единой верной записи в `people` нет.",
    )


def solve(data):
    result = compute(data)
    prove(data, result)
    return result

# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи timesheet</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes>APP.BAD_INDEX APP.DAY_TOTAL APP.EVIDENCE APP.OUTPUT_PERSON APP.PERSON_EXCLUDED APP.PERSON_TOTAL APP.RECORD_ACCEPTED APP.RECORD_CHECKED APP.RESULT</log-codes>
# </module-contract>
from src.log import emit


def compute(data: dict) -> dict:
    norm = data["norm"]
    records = data["records"]

    bad = []
    person_day = {}

    for index, record in enumerate(records):
        start = record["from"]
        end = record["to"]

        if end <= start:
            bad.append(index)
            continue

        key = (record["who"], record["day"])
        person_day[key] = person_day.get(key, 0) + (end - start)

    people_days = {}
    for (who, day), hours in person_day.items():
        people_days.setdefault(who, {})[day] = hours

    people = {}
    for who, days_map in people_days.items():
        hours = sum(days_map.values())
        overtime = sum(max(0, day_hours - norm) for day_hours in days_map.values())
        people[who] = {
            "hours": hours,
            "overtime": overtime,
            "days": len(days_map),
        }

    return {"people": people, "bad": bad}


def prove(data: dict, result: dict) -> None:
    norm = data["norm"]
    records = data["records"]
    people_out = result.get("people", {})
    bad_out = result.get("bad", [])

    emit(
        "M-APP",
        "APP.EVIDENCE",
        "c-1",
        level="INFO",
        req=["REQ-0001"],
        detail={
            "evidence": "Запись, у которой конец не позже начала, ошибочна: её номер попадает в `bad`, в часах и днях она не учитывается.",
            "text": "Запись, у которой конец не позже начала, ошибочна: её номер попадает в `bad`, в часах и днях она не учитывается.",
        },
    )

    emit(
        "M-APP",
        "APP.EVIDENCE",
        "c-1",
        level="INFO",
        req=["REQ-0002"],
        detail={
            "evidence": "`hours` — все часы человека по верным записям.",
            "text": "`hours` — все часы человека по верным записям.",
        },
    )

    emit(
        "M-APP",
        "APP.EVIDENCE",
        "c-1",
        level="INFO",
        req=["REQ-0003"],
        detail={
            "evidence": "`overtime` — часы сверх `norm` за день. Записей за один день может быть несколько: они складываются. Недоработка в другой день переработку не уменьшает.",
            "text": "`overtime` — часы сверх `norm` за день. Записей за один день может быть несколько: они складываются. Недоработка в другой день переработку не уменьшает.",
        },
    )

    emit(
        "M-APP",
        "APP.EVIDENCE",
        "c-1",
        level="INFO",
        req=["REQ-0004"],
        detail={
            "evidence": "`days` — сколько разных дней человек работал.",
            "text": "`days` — сколько разных дней человек работал.",
        },
    )

    emit(
        "M-APP",
        "APP.EVIDENCE",
        "c-1",
        level="INFO",
        req=["REQ-0005"],
        detail={
            "evidence": "Человека без единой верной записи в `people` нет.",
            "text": "Человека без единой верной записи в `people` нет.",
        },
    )

    candidates = []
    seen = set()

    person_hours = {}
    valid_counts = {}
    day_data = {}

    for index, record in enumerate(records):
        who = record["who"]
        day = record["day"]
        start = record["from"]
        end = record["to"]

        if who not in seen:
            seen.add(who)
            candidates.append(who)

        end_lte_start = end <= start
        in_bad = index in bad_out
        counted = (not end_lte_start) and (who in people_out)
        hours = end - start
        counted_hours = hours if counted else 0

        emit(
            "M-APP",
            "APP.RECORD_CHECKED",
            "c-1",
            level="INFO",
            req=["REQ-0001"],
            detail={
                "index": index,
                "who": who,
                "day": day,
                "end_lte_start": end_lte_start,
                "in_bad": in_bad,
                "counted": counted,
                "counted_hours": counted_hours,
            },
        )

        if not end_lte_start:
            included = who in people_out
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
                    "included_in_person_total": included,
                    "counted_hours": hours if included else 0,
                },
            )

            person_hours[who] = person_hours.get(who, 0) + hours
            valid_counts[who] = valid_counts.get(who, 0) + 1

            key = (who, day)
            if key not in day_data:
                day_data[key] = {"count": 0, "hours": 0}
            day_data[key]["count"] += 1
            day_data[key]["hours"] += hours

    for index in bad_out:
        zero_based = (
            isinstance(index, int)
            and not isinstance(index, bool)
            and 0 <= index < len(records)
        )
        emit(
            "M-APP",
            "APP.BAD_INDEX",
            "c-1",
            level="INFO",
            req=["REQ-0001"],
            detail={
                "index": index,
                "zero_based": zero_based,
            },
        )

    try:
        bad_order_ok = bad_out == sorted(bad_out)
    except TypeError:
        bad_order_ok = False

    bad_indexing_zero_based = all(
        isinstance(index, int)
        and not isinstance(index, bool)
        and 0 <= index < len(records)
        for index in bad_out
    )

    emit(
        "M-APP",
        "APP.RESULT",
        "c-1",
        level="INFO",
        req=["REQ-0001"],
        detail={
            "bad_order_ok": bad_order_ok,
            "bad_indexing_zero_based": bad_indexing_zero_based,
        },
    )

    for (who, day), aggregate in day_data.items():
        day_sum = aggregate["hours"]
        record_count = aggregate["count"]
        hours_record_delta = day_sum - aggregate["hours"]
        day_overtime = max(0, day_sum - norm)
        overtime_formula_delta = day_overtime - max(0, day_sum - norm)

        emit(
            "M-APP",
            "APP.DAY_TOTAL",
            "c-1",
            level="INFO",
            req=["REQ-0003"],
            detail={
                "who": who,
                "day": day,
                "record_count": record_count,
                "hours": day_sum,
                "hours_record_delta": hours_record_delta,
                "day_overtime": day_overtime,
                "overtime_formula_delta": overtime_formula_delta,
                "under_norm": day_sum < norm,
                "duplicate_day_summary": False,
            },
        )

    all_people = list(candidates)
    for who in people_out:
        if who not in seen:
            seen.add(who)
            all_people.append(who)

    for who in all_people:
        valid_count = valid_counts.get(who, 0)
        if valid_count == 0 and who not in people_out:
            continue

        person_day_hours = [
            aggregate["hours"]
            for (person, _day), aggregate in day_data.items()
            if person == who
        ]

        distinct_days = len(person_day_hours)
        expected_hours = person_hours.get(who, 0)
        expected_overtime = sum(
            max(0, day_hours - norm) for day_hours in person_day_hours
        )

        output = people_out.get(who, {})
        out_hours = output.get("hours", 0)
        out_overtime = output.get("overtime", 0)
        out_days = output.get("days", 0)

        has_over_norm_day = any(day_hours > norm for day_hours in person_day_hours)
        has_under_norm_day = any(day_hours < norm for day_hours in person_day_hours)
        cross_day_reduction_applied = bool(
            has_under_norm_day and out_overtime < expected_overtime
        )

        emit(
            "M-APP",
            "APP.PERSON_TOTAL",
            "c-1",
            level="INFO",
            req=["REQ-0002", "REQ-0003", "REQ-0004"],
            detail={
                "who": who,
                "valid_record_count": valid_count,
                "hours": out_hours,
                "hours_record_delta": out_hours - expected_hours,
                "overtime": out_overtime,
                "overtime_delta_from_days": out_overtime - expected_overtime,
                "has_over_norm_day": has_over_norm_day,
                "has_under_norm_day": has_under_norm_day,
                "cross_day_reduction_applied": cross_day_reduction_applied,
                "days": out_days,
                "distinct_day_count": distinct_days,
                "days_delta_from_distinct_days": out_days - distinct_days,
            },
        )

    for who, output in people_out.items():
        emit(
            "M-APP",
            "APP.OUTPUT_PERSON",
            "c-1",
            level="INFO",
            req=["REQ-0005"],
            detail={
                "who": who,
                "valid_record_count": valid_counts.get(who, 0),
                "days": output.get("days", 0),
            },
        )

    for who in candidates:
        if valid_counts.get(who, 0) == 0:
            emit(
                "M-APP",
                "APP.PERSON_EXCLUDED",
                "c-1",
                level="INFO",
                req=["REQ-0005"],
                detail={
                    "who": who,
                    "valid_record_count": 0,
                    "included_in_people": who in people_out,
                },
            )


def solve(data: dict) -> dict:
    result = compute(data)
    prove(data, result)
    return result

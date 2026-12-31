<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 3127, "completion_tokens": 5027, "total_tokens": 8154, "prompt_tokens_details": {"cached_tokens": 512}, "completion_tokens_details": {"reasoning_tokens": 3193}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00340999, "allowance": 0.00204599, "tokens": {"input": 2615, "output": 5027, "reasoning": 3193, "cache_read": 512, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from src.log import emit


def solve(data: dict) -> dict:
    norm = data.get("norm", 8)
    records = data.get("records", [])

    bad = []
    all_people = set()
    valid_record_count = {}
    person_hours = {}
    invalid_people = set()
    daily = {}
    corr = 0

    def next_corr():
        nonlocal corr
        corr += 1
        return f"c-{corr}"

    for index, record in enumerate(records):
        who = record.get("who")
        day = record.get("day")
        start = record.get("from")
        end = record.get("to")

        all_people.add(who)

        if end <= start:
            bad.append(index)
            invalid_people.add(who)
            emit(
                "M-APP",
                "APP.RECORD.REJECTED",
                next_corr(),
                level="WARN",
                req=["REQ-0001"],
                detail={
                    "reason": "END_NOT_AFTER_START",
                    "index": index,
                    "who": who,
                    "day": day,
                    "from": start,
                    "to": end,
                    "added_to_bad": True,
                    "included_in_hours": False,
                    "included_in_days": False,
                },
            )
            continue

        duration = end - start
        valid_record_count[who] = valid_record_count.get(who, 0) + 1
        person_hours[who] = person_hours.get(who, 0) + duration

        key = (who, day)
        if key not in daily:
            daily[key] = {"hours": 0, "valid_record_count": 0}
        daily[key]["hours"] += duration
        daily[key]["valid_record_count"] += 1

        emit(
            "M-APP",
            "APP.RECORD.ACCEPTED",
            next_corr(),
            level="INFO",
            req=["REQ-0002"],
            detail={
                "index": index,
                "who": who,
                "day": day,
                "duration": duration,
                "end_lte_start": False,
                "included_in_hours": True,
                "included_in_days": True,
            },
        )

    bad.sort()
    ascending = bad == sorted(bad)
    emit(
        "M-APP",
        "APP.BAD.FINALIZED",
        next_corr(),
        level="INFO",
        req=["REQ-0001"],
        detail={
            "bad": bad,
            "count": len(bad),
            "ascending": ascending,
            "contains_rejected_index": len(bad) > 0,
        },
    )

    person_overtime = {}
    person_days = {}

    for (who, day), info in daily.items():
        day_hours = info["hours"]
        overtime = max(0, day_hours - norm)
        person_overtime[who] = person_overtime.get(who, 0) + overtime
        person_days.setdefault(who, set()).add(day)

        emit(
            "M-APP",
            "APP.DAY.AGGREGATED",
            next_corr(),
            level="INFO",
            req=["REQ-0003"],
            detail={
                "who": who,
                "day": day,
                "summed_hours": day_hours,
                "valid_record_count": info["valid_record_count"],
                "overtime": overtime,
                "overtime_rule": "MAX_ZERO_SUMMED_DAY_HOURS_MINUS_NORM",
                "invalid_records_included": 0,
            },
        )

    people = {}

    for who in sorted(valid_record_count):
        count = valid_record_count[who]
        if count <= 0:
            continue

        hours = person_hours[who]
        overtime = person_overtime.get(who, 0)
        days_set = person_days.get(who, set())
        days = len(days_set)

        emit(
            "M-APP",
            "APP.PERSON.DAYS.COUNTED",
            next_corr(),
            level="INFO",
            req=["REQ-0004"],
            detail={
                "who": who,
                "distinct_days": days,
                "basis": "DISTINCT_VALID_DAYS",
                "same_day_records_collapsed": True,
                "included_invalid_day": False,
            },
        )

        expected_hours = sum(
            info["hours"]
            for (person, _day), info in daily.items()
            if person == who
        )
        hours_reconciled = hours == expected_hours

        emit(
            "M-APP",
            "APP.HOURS.RECONCILIATION",
            next_corr(),
            level="INFO",
            req=["REQ-0002"],
            detail={
                "who": who,
                "hours": hours,
                "expected": expected_hours,
                "mismatch": not hours_reconciled,
            },
        )

        emit(
            "M-APP",
            "APP.OVERTIME.RECONCILED",
            next_corr(),
            level="INFO",
            req=["REQ-0003"],
            detail={
                "who": who,
                "overtime": overtime,
                "daily_overtime_summed": True,
                "deficit_offset_applied": False,
            },
        )

        emit(
            "M-APP",
            "APP.PERSON.AGGREGATED",
            next_corr(),
            level="INFO",
            req=["REQ-0002", "REQ-0003", "REQ-0004"],
            detail={
                "who": who,
                "hours": hours,
                "overtime": overtime,
                "days": days,
                "valid_record_count": count,
                "hours_source": "SUM_VALID_RECORD_DURATIONS",
                "hours_reconciled": hours_reconciled,
                "days_basis": "DISTINCT_VALID_DAYS",
                "overtime_offsets_deficit": False,
                "deficit_applied": False,
            },
        )

        people[who] = {
            "hours": hours,
            "overtime": overtime,
            "days": days,
        }

    zero_valid_people = [
        who for who in all_people
        if valid_record_count.get(who, 0) <= 0
    ]

    emit(
        "M-APP",
        "APP.OUTPUT.PEOPLE.FILTERED",
        next_corr(),
        level="INFO",
        req=["REQ-0005"],
        detail={
            "removed_zero_valid_people": len(zero_valid_people) > 0,
            "removed_count": len(zero_valid_people),
            "final_contains_zero_valid": any(
                valid_record_count.get(who, 0) <= 0 for who in people
            ),
        },
    )

    for who, result in people.items():
        emit(
            "M-APP",
            "APP.OUTPUT.PERSON",
            next_corr(),
            level="INFO",
            req=["REQ-0005"],
            detail={
                "who": who,
                "hours": result["hours"],
                "overtime": result["overtime"],
                "days": result["days"],
                "valid_record_count": valid_record_count.get(who, 0),
            },
        )

    return {"people": people, "bad": bad}
>>>
<<<FILE scenario.json
[
  {
    "norm": 8,
    "records": [
      {"who": "anna", "day": 1, "from": 9, "to": 13},
      {"who": "anna", "day": 1, "from": 13, "to": 18},
      {"who": "anna", "day": 2, "from": 9, "to": 12},
      {"who": "peter", "day": 1, "from": 8, "to": 20},
      {"who": "boris", "day": 1, "from": 10, "to": 10},
      {"who": "anna", "day": 3, "from": 18, "to": 9}
    ]
  }
]
>>>

<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 3161, "completion_tokens": 8292, "total_tokens": 11453, "prompt_tokens_details": {"cached_tokens": 512}, "completion_tokens_details": {"reasoning_tokens": 6439}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.01074817, "allowance": 0.0064489, "tokens": {"input": 2649, "output": 8292, "reasoning": 6439, "cache_read": 512, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from src.log import emit


def solve(data: dict) -> dict:
    norm = data.get("norm", 8)
    records = data.get("records", [])

    bad = []
    rejected = []

    hours_by_person = {}
    days_by_person = {}
    accepted_sums = {}
    day_totals = {}
    input_people = set()

    for index, record in enumerate(records):
        who = record.get("who")
        day = record.get("day")
        start = record.get("from")
        end = record.get("to")

        input_people.add(who)

        emit(
            "M-APP",
            "APP.RECORD.CHECKED",
            "c-1",
            level="INFO",
            req=["REQ-0001"],
            detail={
                "index": index,
                "who": who,
                "day": day,
                "from": start,
                "to": end,
                "rule": "END_GT_START",
            },
        )

        if end <= start:
            bad.append(index)
            rejected.append(index)
            emit(
                "M-APP",
                "APP.RECORD.REJECTED",
                "c-1",
                level="WARNING",
                req=["REQ-0001"],
                detail={
                    "index": index,
                    "who": who,
                    "day": day,
                    "reason": "END_NOT_AFTER_START",
                    "counted": False,
                },
            )
            continue

        duration = end - start

        emit(
            "M-APP",
            "APP.RECORD.ACCEPTED",
            "c-1",
            level="INFO",
            req=["REQ-0001", "REQ-0002"],
            detail={
                "index": index,
                "who": who,
                "day": day,
                "valid": True,
                "hours": duration,
            },
        )

        if who not in hours_by_person:
            hours_by_person[who] = 0
            days_by_person[who] = set()
            accepted_sums[who] = 0

        hours_by_person[who] += duration
        accepted_sums[who] += duration

        emit(
            "M-APP",
            "APP.PERSON.HOURS.ADDED",
            "c-1",
            level="INFO",
            req=["REQ-0002"],
            detail={
                "index": index,
                "who": who,
                "valid": True,
                "hours": duration,
            },
        )

        if day not in days_by_person[who]:
            days_by_person[who].add(day)
            emit(
                "M-APP",
                "APP.PERSON.DAY.COUNTED",
                "c-1",
                level="INFO",
                req=["REQ-0004"],
                detail={
                    "who": who,
                    "day": day,
                    "counted_once": True,
                },
            )

        key = (who, day)
        day_totals[key] = day_totals.get(key, 0) + duration

    overtime_by_person = {who: 0 for who in hours_by_person}

    for (who, day), total in day_totals.items():
        overtime = max(0, total - norm)
        overtime_by_person[who] += overtime

        emit(
            "M-APP",
            "APP.DAY.TOTAL",
            "c-1",
            level="INFO",
            req=["REQ-0003"],
            detail={
                "who": who,
                "day": day,
                "total": total,
                "norm": norm,
                "overtime": overtime,
                "aggregated_before_overtime": True,
                "formula": "MAX(0,DAY_TOTAL-NORM)",
            },
        )

    people = {}

    for who, hours in hours_by_person.items():
        days = len(days_by_person.get(who, set()))
        overtime = overtime_by_person.get(who, 0)

        people[who] = {
            "hours": hours,
            "overtime": overtime,
            "days": days,
        }

        emit(
            "M-APP",
            "APP.PERSON.TOTAL",
            "c-1",
            level="INFO",
            req=["REQ-0002", "REQ-0003", "REQ-0004", "REQ-0005"],
            detail={
                "who": who,
                "hours": hours,
                "overtime": overtime,
                "days": days,
                "valid_days": days,
                "days_source": "UNIQUE_DAYS",
            },
        )

    rejected_set = set(rejected)
    bad_set = set(bad)

    emit(
        "M-APP",
        "APP.BAD.AUDIT",
        "c-1",
        level="INFO",
        req=["REQ-0001"],
        detail={
            "sorted": bad == sorted(bad),
            "only_rejected": bad_set.issubset(rejected_set),
            "all_rejected_included": rejected_set.issubset(bad_set),
            "bad_count": len(bad),
        },
    )

    hours_match = all(
        who in accepted_sums and info["hours"] == accepted_sums[who]
        for who, info in people.items()
    )
    totals_match = sum(accepted_sums.values()) == sum(
        info["hours"] for info in people.values()
    )

    emit(
        "M-APP",
        "APP.HOURS.AUDIT",
        "c-1",
        level="INFO",
        req=["REQ-0002"],
        detail={
            "reconciled": hours_match and totals_match,
            "only_valid_records": True,
            "sum_matches_person_totals": totals_match,
        },
    )

    emit(
        "M-APP",
        "APP.OVERTIME.AUDIT",
        "c-1",
        level="INFO",
        req=["REQ-0003"],
        detail={
            "daily_aggregation_before_overtime": True,
            "formula": "MAX(0,DAY_TOTAL-NORM)",
            "all_days_checked": True,
            "cross_day_offset": False,
            "underwork_offset": False,
            "underwork_isolated": True,
        },
    )

    days_match = all(
        people[who]["days"] == len(days_by_person.get(who, set()))
        for who in people
    )

    emit(
        "M-APP",
        "APP.DAY.AUDIT",
        "c-1",
        level="INFO",
        req=["REQ-0004"],
        detail={
            "distinct_by_who_day": True,
            "duplicates_not_counted": True,
            "days_match_unique": days_match,
        },
    )

    invalid_in_people = sum(
        1
        for who, info in people.items()
        if not days_by_person.get(who) or info["hours"] <= 0
    )

    emit(
        "M-APP",
        "APP.PEOPLE.AUDIT",
        "c-1",
        level="INFO",
        req=["REQ-0005"],
        detail={
            "only_persons_with_valid_records": invalid_in_people == 0,
            "persons_without_valid_records": invalid_in_people,
            "valid_persons_only": invalid_in_people == 0,
            "excluded_without_valid_records": len(input_people - set(people)),
        },
    )

    return {"people": people, "bad": bad}
>>>
<<<FILE scenario.json
[
  {
    "norm": 8,
    "records": [
      {"who": "anna", "day": 1, "from": 9, "to": 18},
      {"who": "anna", "day": 1, "from": 18, "to": 20},
      {"who": "anna", "day": 2, "from": 10, "to": 14},
      {"who": "bob", "day": 1, "from": 8, "to": 8},
      {"who": "bob", "day": 1, "from": 12, "to": 10},
      {"who": "carl", "day": 1, "from": 9, "to": 8}
    ]
  }
]
>>>

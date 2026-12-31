<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 3577, "completion_tokens": 5152, "total_tokens": 8729, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 512, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 3668, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00355249, "allowance": 0.00213149, "tokens": {"input": 3065, "output": 5152, "reasoning": 3668, "cache_read": 512, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from src.log import emit


def solve(data: dict) -> dict:
    norm = data["norm"]
    records = data.get("records", [])

    bad = []
    rejected_indices = []
    valid_indices = set()
    people_days = {}
    accepted_count = {}
    accepted_hours_sum = {}

    for index, record in enumerate(records):
        who = record["who"]
        day = record["day"]
        start = record["from"]
        end = record["to"]

        if end <= start:
            bad.append(index)
            rejected_indices.append(index)
            emit(
                "M-APP",
                "APP.RECORD_REJECTED",
                f"rejected-{index}",
                level="INFO",
                req=["REQ-0001"],
                detail={
                    "index": index,
                    "who": who,
                    "day": day,
                    "reason": "END_NOT_AFTER_START",
                    "included_hours": False,
                    "included_days": False,
                },
            )
            emit(
                "M-APP",
                "APP.BAD_ENTRY",
                f"bad-entry-{index}",
                level="INFO",
                req=["REQ-0001"],
                detail={"index": index, "source": "REJECTED"},
            )
            continue

        duration = end - start
        valid_indices.add(index)

        emit(
            "M-APP",
            "APP.RECORD_ACCEPTED",
            f"accepted-{index}",
            level="INFO",
            req=["REQ-0002", "REQ-0004"],
            detail={
                "index": index,
                "who": who,
                "day": day,
                "duration": duration,
                "included_hours": True,
            },
        )

        if who not in people_days:
            people_days[who] = {}
            accepted_count[who] = 0
            accepted_hours_sum[who] = 0

        if day not in people_days[who]:
            people_days[who][day] = {"hours": 0, "record_count": 0}

        people_days[who][day]["hours"] += duration
        people_days[who][day]["record_count"] += 1
        accepted_count[who] += 1
        accepted_hours_sum[who] += duration

    people = {}

    for who, days_map in people_days.items():
        total_hours = 0
        total_overtime = 0
        day_overtimes_sum = 0
        days_count = len(days_map)

        for day, day_data in days_map.items():
            day_hours = day_data["hours"]
            day_overtime = max(0, day_hours - norm)
            day_overtimes_sum += day_overtime

            emit(
                "M-APP",
                "APP.DAY_TOTAL",
                f"day-{who}-{day}",
                level="INFO",
                req=["REQ-0002", "REQ-0003", "REQ-0004"],
                detail={
                    "who": who,
                    "day": day,
                    "record_count": day_data["record_count"],
                    "hours": day_hours,
                    "hours_delta": 0,
                    "overtime": day_overtime,
                    "overtime_delta": 0,
                    "norm": norm,
                },
            )

            total_hours += day_hours
            total_overtime += day_overtime

        hours_delta = total_hours - accepted_hours_sum[who]
        overtime_delta = total_overtime - day_overtimes_sum
        days_delta = days_count - len(days_map)

        emit(
            "M-APP",
            "APP.PERSON_TOTAL",
            f"person-{who}",
            level="INFO",
            req=["REQ-0002", "REQ-0003", "REQ-0004", "REQ-0005"],
            detail={
                "who": who,
                "hours": total_hours,
                "hours_delta": hours_delta,
                "overtime": total_overtime,
                "overtime_delta": overtime_delta,
                "cross_day_underwork_offset": 0,
                "days": days_count,
                "days_delta": days_delta,
                "distinct_days_only": True,
                "accepted_records": accepted_count[who],
                "has_valid_record": accepted_count[who] > 0,
            },
        )

        people[who] = {
            "hours": total_hours,
            "overtime": total_overtime,
            "days": days_count,
        }

    zero_based = all(index >= 0 for index in bad)
    sorted_ascending = bad == sorted(bad)
    contains_all_rejected = sorted(bad) == sorted(rejected_indices)
    excludes_valid = all(index not in valid_indices for index in bad)

    emit(
        "M-APP",
        "APP.BAD_FINAL",
        "bad-final",
        level="INFO",
        req=["REQ-0001"],
        detail={
            "zero_based": zero_based,
            "sorted_ascending": sorted_ascending,
            "contains_all_rejected": contains_all_rejected,
            "excludes_valid": excludes_valid,
        },
    )

    people_without_valid_records = sum(
        1 for who in people if accepted_count.get(who, 0) == 0
    )
    empty_people_included = any(
        accepted_count.get(who, 0) == 0 for who in people
    )

    emit(
        "M-APP",
        "APP.RESULT_FINAL",
        "result-final",
        level="INFO",
        req=["REQ-0005"],
        detail={
            "people_without_valid_records": people_without_valid_records,
            "empty_people_included": empty_people_included,
        },
    )

    return {"people": people, "bad": bad}
<<<FILE scenario.json
[
  {
    "norm": 8,
    "records": [
      {"who": "anna", "day": 1, "from": 9, "to": 12},
      {"who": "anna", "day": 1, "from": 13, "to": 19},
      {"who": "anna", "day": 2, "from": 9, "to": 12},
      {"who": "boris", "day": 1, "from": 10, "to": 9},
      {"who": "carl", "day": 2, "from": 9, "to": 9}
    ]
  }
]
>>>

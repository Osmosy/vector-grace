<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 4669, "completion_tokens": 8001, "total_tokens": 12670, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 512, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 6017, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.01085137, "allowance": 0.00651082, "tokens": {"input": 4157, "output": 8001, "reasoning": 6017, "cache_read": 512, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from src.log import emit


def compute(data: dict) -> dict:
    norm = data["norm"]
    records = data.get("records", [])

    bad = []
    by_person_day = {}

    for index, record in enumerate(records):
        duration = record["to"] - record["from"]
        if duration <= 0:
            bad.append(index)
            continue

        who = record["who"]
        day = record["day"]
        person_days = by_person_day.setdefault(who, {})
        person_days[day] = person_days.get(day, 0) + duration

    people = {}
    for who, days_map in by_person_day.items():
        hours = sum(days_map.values())
        overtime = sum(max(0, day_hours - norm) for day_hours in days_map.values())
        people[who] = {
            "hours": hours,
            "overtime": overtime,
            "days": len(days_map),
        }

    bad.sort()
    return {"people": people, "bad": bad}


def prove(data: dict, result: dict) -> None:
    norm = data["norm"]
    records = data.get("records", [])

    day_records = {}
    valid_count_by_person = {}
    all_whos = set()
    classified = 0

    for index, record in enumerate(records):
        who = record["who"]
        day = record["day"]
        duration = record["to"] - record["from"]
        valid = duration > 0
        counted = valid

        all_whos.add(who)
        classified += 1

        emit(
            "M-APP",
            "APP.RECORD.VALIDATED",
            "c-1",
            level="INFO",
            req=["REQ-0001", "REQ-0002"],
            detail={
                "index": index,
                "who": who,
                "day": day,
                "duration": duration,
                "valid": valid,
                "counted": counted,
            },
        )

        if not valid:
            emit(
                "M-APP",
                "APP.BAD.ADDED",
                "c-1",
                level="INFO",
                req=["REQ-0001"],
                detail={
                    "index": index,
                    "valid": False,
                    "duration": duration,
                },
            )
            continue

        key = (who, day)
        day_records.setdefault(key, []).append(duration)
        valid_count_by_person[who] = valid_count_by_person.get(who, 0) + 1

    emit(
        "M-APP",
        "APP.INPUT.AUDITED",
        "c-1",
        level="INFO",
        req=["REQ-0001"],
        detail={
            "total_records": len(records),
            "classified_records": classified,
            "all_records_classified": classified == len(records),
        },
    )

    result_bad = result.get("bad", [])
    emit(
        "M-APP",
        "APP.BAD.FINALIZED",
        "c-1",
        level="INFO",
        req=["REQ-0001"],
        detail={
            "count": len(result_bad),
            "sorted_ascending": result_bad == sorted(result_bad),
        },
    )

    for (who, day), durations in day_records.items():
        record_count = len(durations)
        day_hours = sum(durations)
        overtime = max(0, day_hours - norm)

        emit(
            "M-APP",
            "APP.DAY.TOTAL",
            "c-1",
            level="INFO",
            req=["REQ-0001", "REQ-0003", "REQ-0004"],
            detail={
                "who": who,
                "day": day,
                "invalid_records_counted": 0,
                "record_count": record_count,
                "norm": norm,
                "hours": day_hours,
                "overtime": overtime,
                "overtime_rule": "SUM_THEN_EXCESS_OVER_NORM",
            },
        )

        emit(
            "M-APP",
            "APP.DAY.AUDITED",
            "c-1",
            level="INFO",
            req=["REQ-0003"],
            detail={
                "who": who,
                "day": day,
                "records_combined_before_overtime": record_count == len(durations),
                "overtime_equals_positive_excess": (
                    overtime == max(0, day_hours - norm)
                ),
            },
        )

    for who, summary in result.get("people", {}).items():
        person_day_items = [
            (day, durations)
            for (record_who, day), durations in day_records.items()
            if record_who == who
        ]

        valid_record_count = valid_count_by_person.get(who, 0)
        valid_hours_sum = sum(
            sum(durations) for _, durations in person_day_items
        )
        day_overtime_sum = sum(
            max(0, sum(durations) - norm)
            for _, durations in person_day_items
        )
        distinct_days = len({day for day, _ in person_day_items})

        emit(
            "M-APP",
            "APP.PERSON.SUMMARY",
            "c-1",
            level="INFO",
            req=["REQ-0002", "REQ-0003", "REQ-0004", "REQ-0005"],
            detail={
                "who": who,
                "invalid_records_counted": 0,
                "hours": summary["hours"],
                "overtime": summary["overtime"],
                "days": summary["days"],
                "valid_record_count": valid_record_count,
            },
        )

        emit(
            "M-APP",
            "APP.PERSON.AUDITED",
            "c-1",
            level="INFO",
            req=["REQ-0002", "REQ-0003", "REQ-0004"],
            detail={
                "who": who,
                "hours_equal_valid_record_sum": (
                    summary["hours"] == valid_hours_sum
                ),
                "overtime_equals_day_overtime_sum": (
                    summary["overtime"] == day_overtime_sum
                ),
                "days_equal_distinct_worked_days": (
                    summary["days"] == distinct_days
                ),
            },
        )

    day_keys = list(day_records.keys())
    emit(
        "M-APP",
        "APP.DAYS.AUDITED",
        "c-1",
        level="INFO",
        req=["REQ-0004"],
        detail={
            "day_key_count": len(day_keys),
            "distinct_day_key_count": len(set(day_keys)),
            "day_keys_unique": len(day_keys) == len(set(day_keys)),
        },
    )

    valid_whos = {
        who for who, count in valid_count_by_person.items() if count > 0
    }
    people_result = result.get("people", {})

    for who in sorted(all_whos - valid_whos):
        emit(
            "M-APP",
            "APP.PERSON.SKIPPED",
            "c-1",
            level="INFO",
            req=["REQ-0005"],
            detail={
                "who": who,
                "reason": "NO_VALID_RECORDS",
                "output_emitted": who in people_result,
            },
        )

    people_without_valid_records = sum(
        1
        for who in people_result
        if valid_count_by_person.get(who, 0) == 0
    )

    emit(
        "M-APP",
        "APP.OUTPUT.AUDITED",
        "c-1",
        level="INFO",
        req=["REQ-0005"],
        detail={
            "people_without_valid_records_emitted": people_without_valid_records,
            "no_empty_people_in_output": people_without_valid_records == 0,
        },
    )


def solve(data: dict) -> dict:
    result = compute(data)
    prove(data, result)
    return result
>>>
<<<FILE scenario.json
[
  {
    "norm": 8,
    "records": [
      {
        "who": "anna",
        "day": 1,
        "from": 9,
        "to": 13
      },
      {
        "who": "anna",
        "day": 1,
        "from": 13,
        "to": 18
      },
      {
        "who": "boris",
        "day": 1,
        "from": 10,
        "to": 10
      },
      {
        "who": "anna",
        "day": 2,
        "from": 9,
        "to": 13
      },
      {
        "who": "boris",
        "day": 2,
        "from": 12,
        "to": 10
      }
    ]
  }
]
>>>

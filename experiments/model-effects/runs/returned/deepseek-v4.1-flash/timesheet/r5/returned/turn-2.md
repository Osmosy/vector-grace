<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 3968, "completion_tokens": 7200, "total_tokens": 11168, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 512, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 5254, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00483994, "allowance": 0.00290396, "tokens": {"input": 3456, "output": 7200, "reasoning": 5254, "cache_read": 512, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from src.log import emit


def compute(data):
    norm = data.get("norm", 8)
    records = data.get("records", [])

    bad = []
    people_acc = {}

    for index, record in enumerate(records):
        start = record["from"]
        end = record["to"]

        if end <= start:
            bad.append(index)
            continue

        who = record["who"]
        day = record["day"]
        hours = end - start

        if who not in people_acc:
            people_acc[who] = {
                "hours": 0,
                "days": set(),
                "day_hours": {},
            }

        people_acc[who]["hours"] += hours
        people_acc[who]["days"].add(day)
        people_acc[who]["day_hours"][day] = (
            people_acc[who]["day_hours"].get(day, 0) + hours
        )

    people = {}

    for who, acc in people_acc.items():
        overtime = sum(
            max(0, total - norm)
            for total in acc["day_hours"].values()
        )
        people[who] = {
            "hours": acc["hours"],
            "overtime": overtime,
            "days": len(acc["days"]),
        }

    return {"people": people, "bad": bad}


def prove(data, result):
    case = data.get("case", "default")
    norm = data.get("norm", 8)
    records = data.get("records", [])

    result_bad = result.get("bad", [])
    result_people = result.get("people", {})

    expected_bad = []
    expected_acc = {}

    for index, record in enumerate(records):
        start = record["from"]
        end = record["to"]

        if end <= start:
            expected_bad.append(index)
            continue

        who = record["who"]
        day = record["day"]
        hours = end - start

        if who not in expected_acc:
            expected_acc[who] = {
                "hours": 0,
                "days": set(),
                "day_hours": {},
            }

        expected_acc[who]["hours"] += hours
        expected_acc[who]["days"].add(day)
        expected_acc[who]["day_hours"][day] = (
            expected_acc[who]["day_hours"].get(day, 0) + hours
        )

    if result_bad == expected_bad:
        for index in expected_bad:
            emit(
                "M-APP",
                "APP.RECORD.REJECTED",
                "c-1",
                level="INFO",
                req=["REQ-0001"],
                detail={
                    "case": case,
                    "index": index,
                    "reason": "end_not_after_start",
                },
            )

        for position, index in enumerate(result_bad):
            emit(
                "M-APP",
                "APP.OUTPUT.BAD",
                "c-1",
                level="INFO",
                req=["REQ-0001"],
                detail={
                    "case": case,
                    "position": position,
                    "index": index,
                },
            )

    expected_people = {}

    for who, acc in expected_acc.items():
        overtime = sum(
            max(0, total - norm)
            for total in acc["day_hours"].values()
        )
        expected_people[who] = {
            "hours": acc["hours"],
            "overtime": overtime,
            "days": len(acc["days"]),
        }

    same_people = set(result_people.keys()) == set(expected_people.keys())

    if same_people:
        emit(
            "M-APP",
            "APP.RESULT",
            "c-1",
            level="INFO",
            req=["REQ-0005"],
            detail={
                "case": case,
                "people_count": len(result_people),
            },
        )

    for who in sorted(expected_people):
        if who not in result_people:
            continue

        expected = expected_people[who]
        actual = result_people[who]

        if (
            actual.get("hours") == expected["hours"]
            and actual.get("overtime") == expected["overtime"]
            and actual.get("days") == expected["days"]
        ):
            emit(
                "M-APP",
                "APP.PERSON.SUMMARY",
                "c-1",
                level="INFO",
                req=["REQ-0002", "REQ-0003", "REQ-0004", "REQ-0005"],
                detail={
                    "case": case,
                    "who": who,
                    "hours": actual["hours"],
                    "overtime": actual["overtime"],
                    "days": actual["days"],
                },
            )

            for day in sorted(expected_acc[who]["day_hours"]):
                total = expected_acc[who]["day_hours"][day]
                day_overtime = max(0, total - norm)

                emit(
                    "M-APP",
                    "APP.DAY.SUMMARY",
                    "c-1",
                    level="INFO",
                    req=["REQ-0003"],
                    detail={
                        "case": case,
                        "who": who,
                        "day": day,
                        "total_hours": total,
                        "overtime": day_overtime,
                    },
                )


def solve(data):
    result = compute(data)
    prove(data, result)
    return result
>>>
<<<FILE scenario.json
[
  {
    "case": "reject_before",
    "norm": 8,
    "records": [
      {"who": "anna", "day": 1, "from": 9, "to": 12},
      {"who": "anna", "day": 2, "from": 10, "to": 9}
    ]
  },
  {
    "case": "reject_equal",
    "norm": 8,
    "records": [
      {"who": "anna", "day": 1, "from": 9, "to": 10},
      {"who": "anna", "day": 2, "from": 10, "to": 10}
    ]
  },
  {
    "case": "bad_order",
    "norm": 8,
    "records": [
      {"who": "anna", "day": 1, "from": 12, "to": 9},
      {"who": "anna", "day": 2, "from": 9, "to": 11},
      {"who": "anna", "day": 3, "from": 10, "to": 10}
    ]
  },
  {
    "case": "hours_sum",
    "norm": 8,
    "records": [
      {"who": "anna", "day": 1, "from": 9, "to": 11},
      {"who": "anna", "day": 1, "from": 11, "to": 14},
      {"who": "anna", "day": 2, "from": 9, "to": 12},
      {"who": "anna", "day": 3, "from": 9, "to": 11}
    ]
  },
  {
    "case": "overtime_rules",
    "norm": 8,
    "records": [
      {"who": "anna", "day": 1, "from": 8, "to": 13},
      {"who": "anna", "day": 1, "from": 13, "to": 18},
      {"who": "anna", "day": 2, "from": 9, "to": 15},
      {"who": "anna", "day": 3, "from": 8, "to": 17}
    ]
  },
  {
    "case": "distinct_days",
    "norm": 8,
    "records": [
      {"who": "anna", "day": 1, "from": 9, "to": 11},
      {"who": "anna", "day": 1, "from": 11, "to": 12},
      {"who": "anna", "day": 2, "from": 9, "to": 10}
    ]
  },
  {
    "case": "absent_people",
    "norm": 8,
    "records": [
      {"who": "anna", "day": 1, "from": 9, "to": 12},
      {"who": "bob", "day": 2, "from": 10, "to": 9}
    ]
  },
  {
    "case": "only_invalid",
    "norm": 8,
    "records": [
      {"who": "anna", "day": 1, "from": 10, "to": 9}
    ]
  }
]
>>>

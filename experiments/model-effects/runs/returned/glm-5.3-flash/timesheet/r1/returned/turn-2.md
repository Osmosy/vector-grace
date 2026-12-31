<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 1882, "completion_tokens": 1720, "total_tokens": 3602, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 588}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0011423, "allowance": 0.0011423, "tokens": {"input": 1882, "output": 1720, "reasoning": 588, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
```python
# src/app.py


def compute(data):
    norm = data["norm"]
    records = data["records"]
    bad = []
    per_person = {}

    for idx, rec in enumerate(records):
        who = rec["who"]
        if rec["to"] <= rec["from"]:
            bad.append(idx)
            continue
        day_hours = rec["to"] - rec["from"]
        person = per_person.setdefault(who, {"hours": 0, "overtime": 0, "days": set()})
        person["hours"] += day_hours
        person["days"].add(rec["day"])
        day_total = person.setdefault("_day", {}).setdefault(rec["day"], 0) + day_hours
        person["_day"][rec["day"]] = day_total
        day_overtime = max(0, day_total - norm)
        person["overtime"] = sum(max(0, v - norm) for v in person["_day"].values())
        person["_last_day"] = rec["day"]
        person["_last_day_overtime"] = day_overtime
        person["_last_day_hours"] = day_total

    people = {}
    for who, person in per_person.items():
        people[who] = {
            "hours": person["hours"],
            "overtime": person["overtime"],
            "days": len(person["days"]),
        }

    return {"people": people, "bad": bad}


def prove(data, result):
    from src.log import emit

    norm = data["norm"]

    for idx, rec in enumerate(data["records"]):
        if idx in result["bad"]:
            emit(
                "M-APP",
                "APP.RECORD.REJECTED",
                "c-1",
                level="INFO",
                req=["REQ-0001"],
                detail={"index": idx, "reason": "end_not_after_start"},
            )

    seen_days = set()
    for who, person in result["people"].items():
        for rec in data["records"]:
            if rec["who"] != who or rec["to"] <= rec["from"]:
                continue
            key = (who, rec["day"])
            duplicate = key in seen_days
            emit(
                "M-APP",
                "APP.DAY.SEEN",
                "c-5",
                level="INFO",
                req=["REQ-0004"],
                detail={"who": who, "day": rec["day"], "duplicate": duplicate},
            )
            seen_days.add(key)

        day_totals = {}
        for rec in data["records"]:
            if rec["who"] == who and rec["to"] > rec["from"]:
                day_totals[rec["day"]] = day_totals.get(rec["day"], 0) + (rec["to"] - rec["from"])
        for day, day_hours in sorted(day_totals.items()):
            day_overtime = max(0, day_hours - norm)
            emit(
                "M-APP",
                "APP.OVERTIME.DAY",
                "c-4",
                level="INFO",
                req=["REQ-0003"],
                detail={
                    "who": who,
                    "day": day,
                    "day_hours": day_hours,
                    "day_overtime": day_overtime,
                },
            )

        emit(
            "M-APP",
            "APP.PERSON.TOTAL",
            "c-3",
            level="INFO",
            req=["REQ-0002", "REQ-0004", "REQ-0005"],
            detail={
                "who": who,
                "hours": person["hours"],
                "overtime": person["overtime"],
                "days": person["days"],
            },
        )

    bad_whos = {data["records"][idx]["who"] for idx in result["bad"]}
    for who in sorted(bad_whos - set(result["people"])):
        emit(
            "M-APP",
            "APP.PERSON.SKIPPED",
            "c-7",
            level="INFO",
            req=["REQ-0005"],
            detail={"who": who},
        )


def solve(data):
    result = compute(data)
    prove(data, result)
    return result
```

```json
[
  {
    "norm": 8,
    "records": [
      {"who": "anna", "day": 1, "from": 9, "to": 18},
      {"who": "anna", "day": 1, "from": 19, "to": 21}
    ]
  },
  {
    "norm": 8,
    "records": [
      {"who": "boris", "day": 1, "from": 10, "to": 12},
      {"who": "boris", "day": 2, "from": 9, "to": 18}
    ]
  },
  {
    "norm": 8,
    "records": [
      {"who": "vera", "day": 1, "from": 10, "to": 8},
      {"who": "vera", "day": 2, "from": 12, "to": 12}
    ]
  },
  {
    "norm": 8,
    "records": [
      {"who": "gleb", "day": 3, "from": 9, "to": 17}
    ]
  }
]
```

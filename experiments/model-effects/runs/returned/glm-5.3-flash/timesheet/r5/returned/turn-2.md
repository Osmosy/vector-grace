<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 1994, "completion_tokens": 1421, "total_tokens": 3415, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 463}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0010096, "allowance": 0.0010096, "tokens": {"input": 1994, "output": 1421, "reasoning": 463, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
```python
<<<FILE src/app.py
def _valid(rec):
    return rec["to"] > rec["from"]


def compute(data):
    norm = data["norm"]
    people = {}
    bad = []
    per_day = {}

    for idx, rec in enumerate(data["records"]):
        if not _valid(rec):
            bad.append(idx)
            continue
        who = rec["who"]
        day = rec["day"]
        hours = rec["to"] - rec["from"]
        p = people.setdefault(who, {"hours": 0, "overtime": 0, "days": 0})
        p["hours"] += hours
        key = (who, day)
        per_day[key] = per_day.get(key, 0) + hours

    for (who, day) in per_day:
        people[who]["days"] += 1

    for (who, day), hours in per_day.items():
        ot = hours - norm
        if ot > 0:
            people[who]["overtime"] += ot

    return {"people": people, "bad": bad}


def prove(data, result):
    from src.log import emit

    norm = data["norm"]

    for idx, rec in enumerate(data["records"]):
        if not _valid(rec):
            emit("M-APP", "APP.BAD.RECORD", "c-1", level="INFO",
                 req=["REQ-0001"], detail={"index": idx})
        else:
            emit("M-APP", "APP.HOURS.ADD", "c-1", level="INFO",
                 req=["REQ-0002"], detail={"who": rec["who"], "index": idx,
                                           "hours": rec["to"] - rec["from"]})

    per_day = {}
    for rec in data["records"]:
        if not _valid(rec):
            continue
        key = (rec["who"], rec["day"])
        per_day[key] = per_day.get(key, 0) + (rec["to"] - rec["from"])

    for (who, day) in sorted(per_day):
        emit("M-APP", "APP.DAY.COUNTED", "c-1", level="INFO",
             req=["REQ-0004"], detail={"who": who, "day": day})
        ot = per_day[(who, day)] - norm
        if ot < 0:
            ot = 0
        emit("M-APP", "APP.OVERTIME.DAY", "c-1", level="INFO",
             req=["REQ-0003"], detail={"who": who, "day": day, "overtime": ot})

    for who in sorted(result["people"]):
        p = result["people"][who]
        emit("M-APP", "APP.PERSON.RESULT", "c-1", level="INFO",
             req=["REQ-0002", "REQ-0003", "REQ-0004", "REQ-0005"],
             detail={"who": who, "hours": p["hours"],
                     "overtime": p["overtime"], "days": p["days"]})


def solve(data):
    result = compute(data)
    prove(data, result)
    return result
>>>
```

```json
<<<FILE scenario.json
[
  {"norm": 8, "records": [{"who": "anna", "day": 1, "from": 9, "to": 18}]},
  {"norm": 8, "records": [{"who": "anna", "day": 1, "from": 18, "to": 9}, {"who": "anna", "day": 2, "from": 9, "to": 17}]},
  {"norm": 8, "records": [{"who": "anna", "day": 1, "from": 9, "to": 13}, {"who": "anna", "day": 1, "from": 14, "to": 18}, {"who": "anna", "day": 3, "from": 9, "to": 19}, {"who": "bob", "day": 1, "from": 10, "to": 10}]},
  {"norm": 8, "records": [{"who": "carl", "day": 5, "from": 9, "to": 14}, {"who": "carl", "day": 5, "from": 15, "to": 20}]}
]
>>>
```

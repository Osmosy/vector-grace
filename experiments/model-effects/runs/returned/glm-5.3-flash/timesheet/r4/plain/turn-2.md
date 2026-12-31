<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 2051, "completion_tokens": 1705, "total_tokens": 3756, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 924}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00116015, "allowance": 0.00116015, "tokens": {"input": 2051, "output": 1705, "reasoning": 924, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
```python
<<<FILE src/app.py
from src.log import emit


def solve(data: dict) -> dict:
    norm = data.get("norm", 0)
    records = data.get("records", [])

    bad = []
    per_day = {}
    days_by_person = {}

    for i, rec in enumerate(records):
        who = rec.get("who")
        day = rec.get("day")
        start = rec.get("from")
        end = rec.get("to")

        if end is None or start is None or end <= start:
            emit("M-APP", "APP.REC_BAD", "c-1", level="INFO",
                 req=["REQ-0001"], detail={"index": i, "who": who, "day": day})
            bad.append(i)
            continue

        hours = end - start
        emit("M-APP", "APP.REC_ACCEPTED", "c-2", level="INFO",
             req=["REQ-0002"], detail={"index": i, "who": who, "day": day, "hours": hours})

        key = (who, day)
        per_day[key] = per_day.get(key, 0) + hours
        days_by_person.setdefault(who, set()).add(day)

    overtime_by_person = {}
    for (who, day), hours in per_day.items():
        overtime = max(0, hours - norm)
        emit("M-APP", "APP.OVERTIME", "c-5", level="INFO",
             req=["REQ-0003"], detail={"who": who, "day": day, "overtime": overtime})
        overtime_by_person[who] = overtime_by_person.get(who, 0) + overtime

    people = {}
    for who in days_by_person:
        total_hours = sum(h for (w, _), h in per_day.items() if w == who)
        person = {
            "hours": total_hours,
            "overtime": overtime_by_person.get(who, 0),
            "days": len(days_by_person[who]),
        }
        people[who] = person
        emit("M-APP", "APP.PERSON", "c-3", level="INFO",
             req=["REQ-0002", "REQ-0004", "REQ-0005"],
             detail={"who": who, "hours": person["hours"],
                     "overtime": person["overtime"], "days": person["days"]})

    return {"people": people, "bad": bad}
>>>
```

```json
<<<FILE scenario.json
[
  {
    "norm": 8,
    "records": [
      {"who": "anna", "day": 1, "from": 18, "to": 9},
      {"who": "anna", "day": 1, "from": 9, "to": 18}
    ]
  },
  {
    "norm": 8,
    "records": [
      {"who": "bob", "day": 1, "from": 18, "to": 9},
      {"who": "bob", "day": 2, "from": 10, "to": 10}
    ]
  },
  {
    "norm": 8,
    "records": [
      {"who": "carl", "day": 1, "from": 9, "to": 14},
      {"who": "carl", "day": 1, "from": 14, "to": 18},
      {"who": "carl", "day": 2, "from": 9, "to": 12}
    ]
  }
]
>>>
```

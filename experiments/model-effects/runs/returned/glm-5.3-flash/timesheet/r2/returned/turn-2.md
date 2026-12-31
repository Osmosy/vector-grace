<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 2471, "completion_tokens": 1791, "total_tokens": 4262, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 79}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00126615, "allowance": 0.00126615, "tokens": {"input": 2471, "output": 1791, "reasoning": 79, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
```python
# src/app.py

from src.log import emit


def compute(data):
    norm = data["norm"]
    bad = []
    per_day = {}   # (who, day) -> hours
    order = []     # сохраняем порядок появления пар
    for idx, rec in enumerate(data["records"]):
        if rec["to"] <= rec["from"]:
            bad.append(idx)
            continue
        key = (rec["who"], rec["day"])
        if key not in per_day:
            per_day[key] = 0
            order.append(key)
        per_day[key] += rec["to"] - rec["from"]

    people = {}
    for who, day in order:
        hours = per_day[(who, day)]
        overtime = max(0, hours - norm)
        p = people.setdefault(who, {"hours": 0, "overtime": 0, "days": 0})
        p["hours"] += hours
        p["overtime"] += overtime
        p["days"] += 1

    return {"people": people, "bad": bad}


def prove(data, result):
    norm = data["norm"]
    records = data["records"]

    for idx, rec in enumerate(records):
        if idx in result["bad"]:
            emit("M-APP", "APP.REC.BAD", "c-1", level="INFO",
                 req=["REQ-0001"], detail={"index": idx, "who": rec["who"]})
        else:
            emit("M-APP", "APP.REC.ACCEPT", "c-1", level="INFO",
                 req=["REQ-0002"], detail={"index": idx, "who": rec["who"],
                                           "hours": rec["to"] - rec["from"]})

    emit("M-APP", "APP.BAD.FINAL", "c-2", level="INFO",
         req=["REQ-0001"], detail={"bad": result["bad"],
                                   "sorted": result["bad"] == sorted(result["bad"])})

    # сверка REQ-0002: hours равен сумме верных записей
    for who, p in result["people"].items():
        accepted = sum(r["to"] - r["from"] for i, r in enumerate(records)
                       if i not in result["bad"] and r["who"] == who)
        emit("M-APP", "APP.HOURS.CHECK", "c-4", level="INFO",
             req=["REQ-0002"], detail={"who": who, "equal": accepted == p["hours"],
                                       "hours": p["hours"]})

    # сверка REQ-0003: overtime равен сумме дневных переработок
    for who, p in result["people"].items():
        day_totals = {}
        for i, r in enumerate(records):
            if i not in result["bad"] and r["who"] == who:
                day_totals[r["day"]] = day_totals.get(r["day"], 0) + (r["to"] - r["from"])
        overtime_sum = sum(max(0, h - norm) for h in day_totals.values())
        emit("M-APP", "APP.OVERTIME.CHECK", "c-7", level="INFO",
             req=["REQ-0003"], detail={"who": who, "equal": overtime_sum == p["overtime"],
                                       "overtime": p["overtime"]})

    # сверка REQ-0004: days равен числу уникальных дней
    for who, p in result["people"].items():
        days = {r["day"] for i, r in enumerate(records)
                if i not in result["bad"] and r["who"] == who}
        emit("M-APP", "APP.DAYS.CHECK", "c-8", level="INFO",
             req=["REQ-0004"], detail={"who": who, "equal": len(days) == p["days"],
                                       "days": p["days"]})

    for who, p in result["people"].items():
        has_accepted = any(r["who"] == who for i, r in enumerate(records)
                           if i not in result["bad"])
        emit("M-APP", "APP.PERSON.DONE", "c-4", level="INFO",
             req=["REQ-0002", "REQ-0004", "REQ-0005"],
             detail={"who": who, "hours": p["hours"], "overtime": p["overtime"],
                     "days": p["days"], "has_accepted": has_accepted})

    # REQ-0005: люди без верных записей
    seen = {r["who"] for r in records}
    for who in sorted(seen - set(result["people"])):
        emit("M-APP", "APP.PERSON.SKIPPED", "c-10", level="INFO",
             req=["REQ-0005"], detail={"who": who})

    # REQ-0001/0003/0004: дневные суммы по верным записям
    day_totals = {}
    day_order = []
    for i, r in enumerate(records):
        if i in result["bad"]:
            continue
        key = (r["who"], r["day"])
        if key not in day_totals:
            day_totals[key] = 0
            day_order.append(key)
        day_totals[key] += r["to"] - r["from"]
    for who, day in day_order:
        h = day_totals[(who, day)]
        emit("M-APP", "APP.DAY.SUM", "c-3", level="INFO",
             req=["REQ-0003", "REQ-0004"],
             detail={"who": who, "day": day, "hours": h,
                     "overtime": max(0, h - norm), "from_bad": False,
                     "duplicate": False})


def solve(data):
    result = compute(data)
    prove(data, result)
    return result
```

```json
[
  {"norm": 8, "records": [
    {"who": "anna", "day": 1, "from": 9, "to": 18},
    {"who": "anna", "day": 2, "from": 9, "to": 14},
    {"who": "anna", "day": 3, "from": 18, "to": 9},
    {"who": "anna", "day": 3, "from": 10, "to": 20}
  ]},
  {"norm": 8, "records": [
    {"who": "bob", "day": 5, "from": 8, "to": 8},
    {"who": "bob", "day": 6, "from": 12, "to": 12},
    {"who": "bob", "day": 7, "from": 10, "to": 11}
  ]},
  {"norm": 8, "records": [
    {"who": "carl", "day": 1, "from": 9, "to": 18},
    {"who": "carl", "day": 1, "from": 19, "to": 22},
    {"who": "carl", "day": 2, "from": 9, "to": 12},
    {"who": "dave", "day": 1, "from": 20, "to": 10},
    {"who": "dave", "day": 2, "from": 15, "to": 15}
  ]},
  {"norm": 4, "records": [
    {"who": "erin", "day": 1, "from": 1, "to": 3},
    {"who": "erin", "day": 2, "from": 1, "to": 9},
    {"who": "erin", "day": 3, "from": 5, "to": 5}
  ]}
]
```

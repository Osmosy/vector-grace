<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 2252, "completion_tokens": 2129, "total_tokens": 4381, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 1033}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0014023, "allowance": 0.0014023, "tokens": {"input": 2252, "output": 2129, "reasoning": 1033, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from src.log import emit


def compute(data):
    norm = data["norm"]
    people = {}
    bad = []
    for i, rec in enumerate(data["records"]):
        if rec["to"] <= rec["from"]:
            bad.append(i)
            continue
        who = rec["who"]
        p = people.setdefault(who, {"hours": 0, "overtime": 0, "days": set()})
        p["hours"] += rec["to"] - rec["from"]
        p["days"].add(rec["day"])
    result_people = {}
    for who, p in people.items():
        result_people[who] = {
            "hours": p["hours"],
            "overtime": p["overtime"],
            "days": len(p["days"]),
        }
    return {"people": result_people, "bad": bad}


def prove(data, result):
    norm = data["norm"]
    records = data["records"]
    bad = set(result["bad"])

    for i, rec in enumerate(records):
        if i in bad:
            emit("M-APP", "APP.RECORD.BAD", "c-1", level="INFO",
                 req=["REQ-0001"],
                 detail={"index": i, "who": rec["who"], "day": rec["day"]})
        else:
            emit("M-APP", "APP.RECORD.ACCEPTED", "c-1", level="INFO",
                 req=["REQ-0002"],
                 detail={"index": i, "who": rec["who"], "day": rec["day"],
                         "hours": rec["to"] - rec["from"]})

    day_hours = {}
    for i, rec in enumerate(records):
        if i in bad:
            continue
        key = (rec["who"], rec["day"])
        day_hours[key] = day_hours.get(key, 0) + rec["to"] - rec["from"]

    seen_days = set()
    for (who, day), hours in sorted(day_hours.items()):
        emit("M-APP", "APP.DAY.AGGREGATED", "c-1", level="INFO",
             req=["REQ-0004"], detail={"who": who, "day": day})
        overtime = max(0, hours - norm)
        emit("M-APP", "APP.DAY.OVERTIME", "c-1", level="INFO",
             req=["REQ-0003"], detail={"who": who, "day": day,
                                       "overtime": overtime})
        seen_days.add((who, day))

    for who in sorted(result["people"]):
        p = result["people"][who]
        emit("M-APP", "APP.PERSON.HOURS", "c-1", level="INFO",
             req=["REQ-0002"], detail={"who": who, "hours": p["hours"]})
        emit("M-APP", "APP.PERSON.DAYS", "c-1", level="INFO",
             req=["REQ-0004"], detail={"who": who, "days": p["days"]})
        emit("M-APP", "APP.PERSON.OVERTIME", "c-1", level="INFO",
             req=["REQ-0003"], detail={"who": who, "overtime": p["overtime"]})

    all_who = {rec["who"] for rec in records}
    for who in sorted(all_who - set(result["people"].keys())):
        emit("M-APP", "APP.PERSON.EXCLUDED", "c-1", level="INFO",
             req=["REQ-0005"], detail={"who": who})


def solve(data):
    result = compute(data)
    prove(data, result)
    return result
>>>

<<<FILE scenario.json
[
  {
    "norm": 8,
    "records": [
      {"who": "anna", "day": 1, "from": 9, "to": 18}
    ]
  },
  {
    "norm": 8,
    "records": [
      {"who": "anna", "day": 1, "from": 10, "to": 10},
      {"who": "bob", "day": 2, "from": 12, "to": 9}
    ]
  },
  {
    "norm": 8,
    "records": [
      {"who": "anna", "day": 1, "from": 8, "to": 12},
      {"who": "anna", "day": 1, "from": 13, "to": 17},
      {"who": "anna", "day": 3, "from": 9, "to": 13},
      {"who": "bob", "day": 1, "from": 9, "to": 18}
    ]
  },
  {
    "norm": 8,
    "records": [
      {"who": "anna", "day": 1, "from": 9, "to": 18},
      {"who": "carl", "day": 1, "from": 10, "to": 10}
    ]
  }
]
>>>

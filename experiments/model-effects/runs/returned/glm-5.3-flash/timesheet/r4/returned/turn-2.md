<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 2537, "completion_tokens": 2231, "total_tokens": 4768, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 1315}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00149605, "allowance": 0.00149605, "tokens": {"input": 2537, "output": 2231, "reasoning": 1315, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from src.log import emit


def compute(data):
    norm = data["norm"]
    records = data["records"]
    bad = []
    per = {}
    for i, r in enumerate(records):
        if r["to"] <= r["from"]:
            bad.append(i)
            continue
        p = per.setdefault(r["who"], {"hours": 0, "days": set()})
        p["hours"] += r["to"] - r["from"]
        p["days"].add(r["day"])
    people = {}
    for who, p in per.items():
        overtime = 0
        for day in sorted(p["days"]):
            day_hours = sum(
                r["to"] - r["from"]
                for r in records
                if r["who"] == who and r["day"] == day and r["to"] > r["from"]
            )
            overtime += max(0, day_hours - norm)
        people[who] = {
            "hours": p["hours"],
            "overtime": overtime,
            "days": len(p["days"]),
        }
    return {"people": people, "bad": bad}


def prove(data, result):
    records = data["records"]
    norm = data["norm"]
    for i in result["bad"]:
        r = records[i]
        emit("M-APP", "APP.REC.BAD", "c-1", level="INFO", req=["REQ-0001"],
             detail={"index": i, "who": r["who"], "from": r["from"], "to": r["to"]})
    for who, info in result["people"].items():
        emit("M-APP", "APP.PERSON.ACCEPTED", "c-1", level="INFO", req=["REQ-0005"],
             detail={"who": who})
        emit("M-APP", "APP.PERSON.HOURS", "c-1", level="INFO", req=["REQ-0002"],
             detail={"who": who, "hours": info["hours"]})
        emit("M-APP", "APP.PERSON.DAYS", "c-1", level="INFO", req=["REQ-0004"],
             detail={"who": who, "days": info["days"]})
        overtime_total = 0
        days = sorted({r["day"] for r in records if r["who"] == who and r["to"] > r["from"]})
        for day in days:
            day_hours = sum(
                r["to"] - r["from"]
                for r in records
                if r["who"] == who and r["day"] == day and r["to"] > r["from"]
            )
            day_overtime = max(0, day_hours - norm)
            overtime_total += day_overtime
            emit("M-APP", "APP.DAY.OVERTIME", "c-1", level="INFO", req=["REQ-0003"],
                 detail={"who": who, "day": day, "day_hours": day_hours,
                         "overtime": day_overtime})
        emit("M-APP", "APP.PERSON.OVERTIME", "c-1", level="INFO", req=["REQ-0003"],
             detail={"who": who, "overtime": overtime_total})


def solve(data):
    result = compute(data)
    prove(data, result)
    return result
>>>

<<<FILE scenario.json
[
  {"norm": 8, "records": [{"who": "anna", "day": 1, "from": 18, "to": 9}]},
  {"norm": 8, "records": [{"who": "anna", "day": 1, "from": 9, "to": 18}]},
  {"norm": 8, "records": [{"who": "anna", "day": 1, "from": 9, "to": 14}, {"who": "anna", "day": 1, "from": 15, "to": 21}]},
  {"norm": 8, "records": [{"who": "anna", "day": 1, "from": 9, "to": 19}, {"who": "anna", "day": 2, "from": 9, "to": 16}]}
]
>>>

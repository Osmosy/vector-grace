<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 1884, "completion_tokens": 1139, "total_tokens": 3023, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 423}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0008521, "allowance": 0.0008521, "tokens": {"input": 1884, "output": 1139, "reasoning": 423, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
def solve(data: dict) -> dict:
    from src.log import emit

    norm = data.get("norm", 0)
    people = {}
    bad = []

    per_day = {}

    for idx, rec in enumerate(data.get("records", [])):
        who = rec.get("who")
        day = rec.get("day")
        frm = rec.get("from")
        to = rec.get("to")
        if to is None or frm is None or to <= frm:
            emit("M-APP", "APP.REC.BAD", "c-1", level="INFO",
                 req=["REQ-0001"], detail={"index": idx, "who": who, "day": day})
            bad.append(idx)
            continue
        hours = to - frm
        emit("M-APP", "APP.REC.OK", "c-1", level="INFO",
             req=["REQ-0001", "REQ-0002"], detail={"index": idx, "who": who, "day": day, "hours": hours})
        p = people.setdefault(who, {"hours": 0, "overtime": 0, "days": set()})
        p["hours"] += hours
        p["days"].add(day)
        per_day.setdefault(who, {}).setdefault(day, 0)
        per_day[who][day] += hours

    result = {}
    for who, p in people.items():
        overtime = 0
        for day, dhours in sorted(per_day[who].items()):
            emit("M-APP", "APP.DAY.SUM", "c-1", level="INFO",
                 req=["REQ-0003", "REQ-0004"],
                 detail={"who": who, "day": day, "hours": dhours})
            if dhours > norm:
                overtime += dhours - norm
        days = len(p["days"])
        result[who] = {"hours": p["hours"], "overtime": overtime, "days": days}
        emit("M-APP", "APP.PERSON.RESULT", "c-1", level="INFO",
             req=["REQ-0002", "REQ-0003", "REQ-0004", "REQ-0005"],
             detail={"who": who, "hours": p["hours"], "overtime": overtime, "days": days})

    return {"people": result, "bad": bad}
>>>

<<<FILE scenario.json
[
  {"norm": 8, "records": [{"who": "anna", "day": 1, "from": 9, "to": 18}]},
  {"norm": 8, "records": [{"who": "bob", "day": 1, "from": 18, "to": 9}]},
  {"norm": 8, "records": [{"who": "carol", "day": 1, "from": 9, "to": 18}, {"who": "carol", "day": 1, "from": 10, "to": 11}]},
  {"norm": 8, "records": [{"who": "dave", "day": 1, "from": 9, "to": 15}, {"who": "dave", "day": 2, "from": 9, "to": 17}]}
]
>>>

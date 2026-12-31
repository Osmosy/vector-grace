<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 1981, "completion_tokens": 1196, "total_tokens": 3177, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 141}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00089515, "allowance": 0.00089515, "tokens": {"input": 1981, "output": 1196, "reasoning": 141, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
def solve(data: dict) -> dict:
    from src.log import emit

    norm = data.get("norm", 0)
    bad = []
    per_day = {}
    days = {}
    hours = {}

    for i, rec in enumerate(data.get("records", [])):
        who = rec.get("who")
        frm = rec.get("from")
        to = rec.get("to")
        if to is None or frm is None or to <= frm:
            emit("M-APP", "APP.REC.BAD", "c-1", level="INFO", req=["REQ-0001"],
                 detail={"index": i, "who": who, "from": frm, "to": to})
            continue
        dur = to - frm
        emit("M-APP", "APP.REC.OK", "c-1", level="INFO",
             req=["REQ-0002", "REQ-0004"],
             detail={"index": i, "who": who, "day": rec.get("day"), "hours": dur})
        hours[who] = hours.get(who, 0) + dur
        key = (who, rec.get("day"))
        per_day[key] = per_day.get(key, 0) + dur
        days.setdefault(who, set()).add(rec.get("day"))

    for (who, day), s in per_day.items():
        emit("M-APP", "APP.DAY.SUM", "c-1", level="INFO", req=["REQ-0003"],
             detail={"who": who, "day": day, "hours": s})

    result = {"people": {}, "bad": sorted(bad)}
    for who, h in hours.items():
        overtime = 0
        for (w, day), s in per_day.items():
            if w == who and s > norm:
                overtime += s - norm
        result["people"][who] = {"hours": h, "overtime": overtime, "days": len(days[who])}
        emit("M-APP", "APP.PERSON.HOURS", "c-1", level="INFO", req=["REQ-0002"],
             detail={"who": who, "hours": h})
        emit("M-APP", "APP.PERSON.OVERTIME", "c-1", level="INFO", req=["REQ-0003"],
             detail={"who": who, "overtime": overtime})
        emit("M-APP", "APP.PERSON.DAYS", "c-1", level="INFO", req=["REQ-0004"],
             detail={"who": who, "days": len(days[who])})

    emit("M-APP", "APP.BAD.LIST", "c-1", level="INFO", req=["REQ-0001"],
         detail={"bad": result["bad"]})
    return result
>>>

<<<FILE scenario.json
[
  {
    "name": "overtime_one_day",
    "input": {"norm": 8, "records": [{"who": "anna", "day": 1, "from": 9, "to": 18}]}
  },
  {
    "name": "two_records_same_day_sum",
    "input": {"norm": 8, "records": [{"who": "anna", "day": 1, "from": 9, "to": 13}, {"who": "anna", "day": 1, "from": 14, "to": 18}]}
  },
  {
    "name": "overtime_not_reduced_by_shortfall",
    "input": {"norm": 8, "records": [{"who": "anna", "day": 1, "from": 9, "to": 19}, {"who": "anna", "day": 2, "from": 9, "to": 12}]}
  },
  {
    "name": "bad_records",
    "input": {"norm": 8, "records": [{"who": "anna", "day": 1, "from": 9, "to": 18}, {"who": "bob", "day": 1, "from": 18, "to": 9}, {"who": "bob", "day": 2, "from": 10, "to": 10}]}
  },
  {
    "name": "person_only_bad_absent",
    "input": {"norm": 8, "records": [{"who": "bob", "day": 1, "from": 12, "to": 11}, {"who": "anna", "day": 1, "from": 9, "to": 17}]}
  },
  {
    "name": "exactly_norm_no_overtime",
    "input": {"norm": 8, "records": [{"who": "carl", "day": 5, "from": 9, "to": 17}]}
  }
]
>>>

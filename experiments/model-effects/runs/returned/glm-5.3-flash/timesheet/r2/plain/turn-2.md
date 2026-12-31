<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 1847, "completion_tokens": 1077, "total_tokens": 2924, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 106}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00081555, "allowance": 0.00081555, "tokens": {"input": 1847, "output": 1077, "reasoning": 106, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from src.log import emit


def solve(data: dict) -> dict:
    norm = data["norm"]
    people = {}
    bad = []

    for idx, rec in enumerate(data["records"]):
        who = rec["who"]
        day = rec["day"]
        if rec["to"] <= rec["from"]:
            bad.append(idx)
            emit("M-APP", "APP.REC.BAD", "c-1", level="INFO", req=["REQ-0001"],
                 detail={"index": idx, "who": who, "day": day,
                         "from": rec["from"], "to": rec["to"],
                         "reason": "to_not_after_from"})
            continue
        hours = rec["to"] - rec["from"]
        emit("M-APP", "APP.REC.OK", "c-1", level="INFO", req=["REQ-0002"],
             detail={"index": idx, "who": who, "day": day, "hours": hours})
        p = people.setdefault(who, {"hours": 0, "overtime": 0, "days": set()})
        p["hours"] += hours
        p["days"].add(day)

    for who, p in people.items():
        for day in sorted(p["days"]):
            pass

    result = {}
    for who, p in people.items():
        day_totals = {}
        for idx, rec in enumerate(data["records"]):
            if rec["who"] == who and rec["to"] > rec["from"]:
                day_totals[rec["day"]] = day_totals.get(rec["day"], 0) + (rec["to"] - rec["from"])
        overtime = 0
        for day in sorted(day_totals):
            day_hours = day_totals[day]
            day_ot = max(0, day_hours - norm)
            overtime += day_ot
            emit("M-APP", "APP.DAY.DONE", "c-1", level="INFO", req=["REQ-0003"],
                 detail={"who": who, "day": day, "hours": day_hours,
                         "overtime": day_ot, "norm": norm})
        result[who] = {"hours": p["hours"], "overtime": overtime, "days": len(p["days"])}
        emit("M-APP", "APP.PERSON.DONE", "c-1", level="INFO",
             req=["REQ-0002", "REQ-0003", "REQ-0004"],
             detail={"who": who, "hours": p["hours"], "overtime": overtime,
                     "days": len(p["days"])})

    seen = {r["who"] for r in data["records"]}
    for who in sorted(seen):
        if who not in result:
            emit("M-APP", "APP.PERSON.SKIPPED", "c-1", level="INFO", req=["REQ-0005"],
                 detail={"who": who, "reason": "no_valid_records"})

    return {"people": result, "bad": bad}
>>>

<<<FILE scenario.json
[
  {
    "name": "one_bad_record",
    "input": {
      "norm": 8,
      "records": [
        {"who": "anna", "day": 1, "from": 9, "to": 18},
        {"who": "anna", "day": 2, "from": 10, "to": 10},
        {"who": "anna", "day": 3, "from": 12, "to": 8}
      ]
    }
  },
  {
    "name": "several_records_one_day_overtime",
    "input": {
      "norm": 8,
      "records": [
        {"who": "bob", "day": 1, "from": 9, "to": 13},
        {"who": "bob", "day": 1, "from": 14, "to": 19},
        {"who": "bob", "day": 2, "from": 9, "to": 12}
      ]
    }
  },
  {
    "name": "only_bad_person_skipped",
    "input": {
      "norm": 8,
      "records": [
        {"who": "carl", "day": 1, "from": 18, "to": 9},
        {"who": "dave", "day": 1, "from": 9, "to": 17}
      ]
    }
  }
]
>>>

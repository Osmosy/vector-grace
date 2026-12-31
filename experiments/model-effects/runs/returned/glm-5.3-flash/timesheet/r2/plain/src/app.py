# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи timesheet</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes>APP.DAY.DONE APP.PERSON.DONE APP.PERSON.SKIPPED APP.REC.BAD APP.REC.OK</log-codes>
# </module-contract>
from src.log import emit


def solve(data: dict) -> dict:
    norm = data.get("norm", 8)
    records = data.get("records") or []
    people = {}
    bad = []

    for idx, rec in enumerate(records):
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
        p = people.setdefault(who, {"hours": 0, "days": set()})
        p["hours"] += hours
        p["days"].add(day)

    result = {}
    for who, p in people.items():
        day_totals = {}
        for rec in records:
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

    seen = {r["who"] for r in records}
    for who in sorted(seen):
        if who not in result:
            emit("M-APP", "APP.PERSON.SKIPPED", "c-1", level="INFO", req=["REQ-0005"],
                 detail={"who": who, "reason": "no_valid_records"})

    return {"people": result, "bad": bad}

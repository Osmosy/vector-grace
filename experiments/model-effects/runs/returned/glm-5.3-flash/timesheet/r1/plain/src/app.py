# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи timesheet</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes>APP.DAY.SUM APP.PERSON.RESULT APP.REC.BAD APP.REC.OK</log-codes>
# </module-contract>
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

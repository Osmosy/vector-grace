# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи timesheet</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes>APP.BAD.LIST APP.DAY.SUM APP.PERSON.DAYS APP.PERSON.HOURS APP.PERSON.OVERTIME APP.REC.BAD APP.REC.OK</log-codes>
# </module-contract>
from src.log import emit


def solve(data: dict) -> dict:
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
            bad.append(i)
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

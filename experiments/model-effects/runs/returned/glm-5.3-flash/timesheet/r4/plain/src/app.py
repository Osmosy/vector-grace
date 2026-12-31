# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи timesheet</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes>APP.OVERTIME APP.PERSON APP.REC_ACCEPTED APP.REC_BAD</log-codes>
# </module-contract>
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

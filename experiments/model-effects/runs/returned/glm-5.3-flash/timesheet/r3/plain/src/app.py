# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи timesheet</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes>APP.DAY.SUM APP.PEOPLE.FINAL APP.REC.BAD APP.REC.OK</log-codes>
# </module-contract>
def solve(data: dict) -> dict:
    from src.log import emit

    norm = data.get("norm", 0)
    records = data.get("records", [])

    day_totals = {}  # (who, day) -> total hours
    bad = []

    for idx, rec in enumerate(records):
        who = rec.get("who")
        day = rec.get("day")
        start = rec.get("from")
        end = rec.get("to")
        if end is None or start is None or end <= start:
            bad.append(idx)
            emit("M-APP", "APP.REC.BAD", "c-1", level="INFO",
                 req=["REQ-0001"], detail={"idx": idx, "who": who, "day": day})
            continue
        hours = end - start
        emit("M-APP", "APP.REC.OK", "c-1", level="INFO",
             req=["REQ-0002"], detail={"idx": idx, "who": who, "day": day, "hours": hours})
        day_totals[(who, day)] = day_totals.get((who, day), 0) + hours

    overtime_by_person = {}
    days_by_person = {}
    hours_by_person = {}
    for (who, day) in sorted(day_totals.keys(), key=lambda k: (str(k[0]), k[1])):
        total = day_totals[(who, day)]
        overtime = max(0, total - norm)
        emit("M-APP", "APP.DAY.SUM", "c-1", level="INFO",
             req=["REQ-0003", "REQ-0004"],
             detail={"who": who, "day": day, "total": total, "overtime": overtime})
        overtime_by_person[who] = overtime_by_person.get(who, 0) + overtime
        days_by_person[who] = days_by_person.get(who, 0) + 1
        hours_by_person[who] = hours_by_person.get(who, 0) + total

    result_people = {}
    for who in sorted(hours_by_person, key=str):
        detail = {
            "who": who,
            "hours": hours_by_person[who],
            "overtime": overtime_by_person.get(who, 0),
            "days": days_by_person.get(who, 0),
        }
        result_people[who] = {"hours": detail["hours"],
                              "overtime": detail["overtime"],
                              "days": detail["days"]}
        emit("M-APP", "APP.PEOPLE.FINAL", "c-1", level="INFO",
             req=["REQ-0002", "REQ-0003", "REQ-0004", "REQ-0005"], detail=detail)

    return {"people": result_people, "bad": bad}

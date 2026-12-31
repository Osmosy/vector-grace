# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи timesheet</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes>APP.BAD.RECORD APP.DAY.COUNTED APP.HOURS.ADD APP.OVERTIME.DAY APP.PERSON.RESULT</log-codes>
# </module-contract>
def _valid(rec):
    return rec["to"] > rec["from"]


def compute(data):
    norm = data["norm"]
    people = {}
    bad = []
    per_day = {}

    for idx, rec in enumerate(data["records"]):
        if not _valid(rec):
            bad.append(idx)
            continue
        who = rec["who"]
        day = rec["day"]
        hours = rec["to"] - rec["from"]
        p = people.setdefault(who, {"hours": 0, "overtime": 0, "days": 0})
        p["hours"] += hours
        key = (who, day)
        per_day[key] = per_day.get(key, 0) + hours

    for (who, day) in per_day:
        people[who]["days"] += 1

    for (who, day), hours in per_day.items():
        ot = hours - norm
        if ot > 0:
            people[who]["overtime"] += ot

    return {"people": people, "bad": bad}


def prove(data, result):
    from src.log import emit

    norm = data["norm"]

    for idx, rec in enumerate(data["records"]):
        if not _valid(rec):
            emit("M-APP", "APP.BAD.RECORD", "c-1", level="INFO",
                 req=["REQ-0001"], detail={"index": idx})
        else:
            emit("M-APP", "APP.HOURS.ADD", "c-1", level="INFO",
                 req=["REQ-0002"], detail={"who": rec["who"], "index": idx,
                                           "hours": rec["to"] - rec["from"]})

    per_day = {}
    for rec in data["records"]:
        if not _valid(rec):
            continue
        key = (rec["who"], rec["day"])
        per_day[key] = per_day.get(key, 0) + (rec["to"] - rec["from"])

    for (who, day) in sorted(per_day):
        emit("M-APP", "APP.DAY.COUNTED", "c-1", level="INFO",
             req=["REQ-0004"], detail={"who": who, "day": day})
        ot = per_day[(who, day)] - norm
        if ot < 0:
            ot = 0
        emit("M-APP", "APP.OVERTIME.DAY", "c-1", level="INFO",
             req=["REQ-0003"], detail={"who": who, "day": day, "overtime": ot})

    for who in sorted(result["people"]):
        p = result["people"][who]
        emit("M-APP", "APP.PERSON.RESULT", "c-1", level="INFO",
             req=["REQ-0002", "REQ-0003", "REQ-0004", "REQ-0005"],
             detail={"who": who, "hours": p["hours"],
                     "overtime": p["overtime"], "days": p["days"]})


def solve(data):
    result = compute(data)
    prove(data, result)
    return result

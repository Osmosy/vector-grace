# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи timesheet</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes>APP.DAY.AGGREGATED APP.DAY.OVERTIME APP.PERSON.DAYS APP.PERSON.EXCLUDED APP.PERSON.HOURS APP.PERSON.OVERTIME APP.RECORD.ACCEPTED APP.RECORD.BAD APP.RECORD.EXCLUDED</log-codes>
# </module-contract>
from src.log import emit


def compute(data):
    norm = data["norm"]
    people = {}
    bad = []
    for i, rec in enumerate(data["records"]):
        if rec["to"] <= rec["from"]:
            bad.append(i)
            continue
        who = rec["who"]
        p = people.setdefault(who, {"hours": 0, "overtime": 0, "days": set()})
        p["hours"] += rec["to"] - rec["from"]
        p["days"].add(rec["day"])
    result_people = {}
    for who, p in people.items():
        result_people[who] = {
            "hours": p["hours"],
            "overtime": p["overtime"],
            "days": len(p["days"]),
        }
    return {"people": result_people, "bad": bad}


def prove(data, result):
    norm = data["norm"]
    records = data["records"]
    bad = set(result["bad"])

    for i, rec in enumerate(records):
        if i in bad:
            emit("M-APP", "APP.RECORD.BAD", "c-1", level="INFO",
                 req=["REQ-0001"],
                 detail={"index": i, "who": rec["who"], "day": rec["day"]})
            emit("M-APP", "APP.RECORD.EXCLUDED", "c-1", level="INFO",
                 req=["REQ-0001"],
                 detail={"index": i, "who": rec["who"], "day": rec["day"],
                         "hours": 0, "days": 0})
        else:
            emit("M-APP", "APP.RECORD.ACCEPTED", "c-1", level="INFO",
                 req=["REQ-0002"],
                 detail={"index": i, "who": rec["who"], "day": rec["day"],
                         "hours": rec["to"] - rec["from"]})

    day_hours = {}
    for i, rec in enumerate(records):
        if i in bad:
            continue
        key = (rec["who"], rec["day"])
        day_hours[key] = day_hours.get(key, 0) + rec["to"] - rec["from"]

    for (who, day), hours in sorted(day_hours.items()):
        emit("M-APP", "APP.DAY.AGGREGATED", "c-1", level="INFO",
             req=["REQ-0004"], detail={"who": who, "day": day})
        overtime = max(0, hours - norm)
        emit("M-APP", "APP.DAY.OVERTIME", "c-1", level="INFO",
             req=["REQ-0003"], detail={"who": who, "day": day,
                                       "overtime": overtime})

    for who in sorted(result["people"]):
        p = result["people"][who]
        emit("M-APP", "APP.PERSON.HOURS", "c-1", level="INFO",
             req=["REQ-0002"], detail={"who": who, "hours": p["hours"]})
        emit("M-APP", "APP.PERSON.DAYS", "c-1", level="INFO",
             req=["REQ-0004"], detail={"who": who, "days": p["days"]})
        emit("M-APP", "APP.PERSON.OVERTIME", "c-1", level="INFO",
             req=["REQ-0003"], detail={"who": who, "overtime": p["overtime"]})

    all_who = {rec["who"] for rec in records}
    for who in sorted(all_who - set(result["people"].keys())):
        emit("M-APP", "APP.PERSON.EXCLUDED", "c-1", level="INFO",
             req=["REQ-0005"], detail={"who": who})


def solve(data):
    result = compute(data)
    prove(data, result)
    return result

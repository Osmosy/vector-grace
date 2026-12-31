# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи timesheet</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes>APP.DAY.OVERTIME APP.PERSON.ACCEPTED APP.PERSON.DAYS APP.PERSON.HOURS APP.PERSON.OVERTIME APP.REC.BAD APP.SUMMARY</log-codes>
# </module-contract>
from src.log import emit


def compute(data):
    norm = data["norm"]
    records = data["records"]
    bad = []
    per = {}
    for i, r in enumerate(records):
        if r["to"] <= r["from"]:
            bad.append(i)
            continue
        p = per.setdefault(r["who"], {"hours": 0, "days": set()})
        p["hours"] += r["to"] - r["from"]
        p["days"].add(r["day"])
    people = {}
    for who, p in per.items():
        overtime = 0
        for day in sorted(p["days"]):
            day_hours = sum(
                r["to"] - r["from"]
                for r in records
                if r["who"] == who and r["day"] == day and r["to"] > r["from"]
            )
            overtime += max(0, day_hours - norm)
        people[who] = {
            "hours": p["hours"],
            "overtime": overtime,
            "days": len(p["days"]),
        }
    return {"people": people, "bad": bad}


def prove(data, result):
    records = data["records"]
    norm = data["norm"]
    for i in result["bad"]:
        r = records[i]
        emit("M-APP", "APP.REC.BAD", "c-1", level="INFO", req=["REQ-0001"],
             detail={"index": i, "who": r["who"], "from": r["from"], "to": r["to"]})
    for who, info in result["people"].items():
        emit("M-APP", "APP.PERSON.ACCEPTED", "c-1", level="INFO", req=["REQ-0005"],
             detail={"who": who})
        emit("M-APP", "APP.PERSON.HOURS", "c-1", level="INFO", req=["REQ-0002"],
             detail={"who": who, "hours": info["hours"]})
        emit("M-APP", "APP.PERSON.DAYS", "c-1", level="INFO", req=["REQ-0004"],
             detail={"who": who, "days": info["days"]})
        overtime_total = 0
        days = sorted({r["day"] for r in records if r["who"] == who and r["to"] > r["from"]})
        for day in days:
            day_hours = sum(
                r["to"] - r["from"]
                for r in records
                if r["who"] == who and r["day"] == day and r["to"] > r["from"]
            )
            day_overtime = max(0, day_hours - norm)
            overtime_total += day_overtime
            emit("M-APP", "APP.DAY.OVERTIME", "c-1", level="INFO", req=["REQ-0003"],
                 detail={"who": who, "day": day, "day_hours": day_hours,
                         "overtime": day_overtime})
        emit("M-APP", "APP.PERSON.OVERTIME", "c-1", level="INFO", req=["REQ-0003"],
             detail={"who": who, "overtime": overtime_total})
    emit("M-APP", "APP.SUMMARY", "c-1", level="INFO", req=["REQ-0001"],
         detail={"bad": result["bad"]})


def solve(data):
    result = compute(data)
    prove(data, result)
    return result

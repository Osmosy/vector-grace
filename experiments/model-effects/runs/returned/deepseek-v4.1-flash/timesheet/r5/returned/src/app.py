# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи timesheet</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes>APP.DAY.SUMMARY APP.OUTPUT.BAD APP.PERSON.SUMMARY APP.RECORD.REJECTED APP.RESULT</log-codes>
# </module-contract>
from src.log import emit


def compute(data):
    norm = data.get("norm", 8)
    records = data.get("records", [])

    bad = []
    people_acc = {}

    for index, record in enumerate(records):
        start = record["from"]
        end = record["to"]

        if end <= start:
            bad.append(index)
            continue

        who = record["who"]
        day = record["day"]
        hours = end - start

        if who not in people_acc:
            people_acc[who] = {
                "hours": 0,
                "days": set(),
                "day_hours": {},
            }

        people_acc[who]["hours"] += hours
        people_acc[who]["days"].add(day)
        people_acc[who]["day_hours"][day] = (
            people_acc[who]["day_hours"].get(day, 0) + hours
        )

    people = {}

    for who, acc in people_acc.items():
        overtime = sum(
            max(0, total - norm)
            for total in acc["day_hours"].values()
        )
        people[who] = {
            "hours": acc["hours"],
            "overtime": overtime,
            "days": len(acc["days"]),
        }

    return {"people": people, "bad": bad}


def prove(data, result):
    case = data.get("case", "default")
    norm = data.get("norm", 8)
    records = data.get("records", [])

    result_bad = result.get("bad", [])
    result_people = result.get("people", {})

    expected_bad = []
    expected_acc = {}

    for index, record in enumerate(records):
        start = record["from"]
        end = record["to"]

        if end <= start:
            expected_bad.append(index)
            continue

        who = record["who"]
        day = record["day"]
        hours = end - start

        if who not in expected_acc:
            expected_acc[who] = {
                "hours": 0,
                "days": set(),
                "day_hours": {},
            }

        expected_acc[who]["hours"] += hours
        expected_acc[who]["days"].add(day)
        expected_acc[who]["day_hours"][day] = (
            expected_acc[who]["day_hours"].get(day, 0) + hours
        )

    if result_bad == expected_bad:
        for index in expected_bad:
            emit(
                "M-APP",
                "APP.RECORD.REJECTED",
                "c-1",
                level="INFO",
                req=["REQ-0001"],
                detail={
                    "case": case,
                    "index": index,
                    "reason": "end_not_after_start",
                },
            )

        for position, index in enumerate(result_bad):
            emit(
                "M-APP",
                "APP.OUTPUT.BAD",
                "c-1",
                level="INFO",
                req=["REQ-0001"],
                detail={
                    "case": case,
                    "position": position,
                    "index": index,
                },
            )

    expected_people = {}

    for who, acc in expected_acc.items():
        overtime = sum(
            max(0, total - norm)
            for total in acc["day_hours"].values()
        )
        expected_people[who] = {
            "hours": acc["hours"],
            "overtime": overtime,
            "days": len(acc["days"]),
        }

    same_people = set(result_people.keys()) == set(expected_people.keys())

    if same_people:
        emit(
            "M-APP",
            "APP.RESULT",
            "c-1",
            level="INFO",
            req=["REQ-0005"],
            detail={
                "case": case,
                "people_count": len(result_people),
            },
        )

    for who in sorted(expected_people):
        if who not in result_people:
            continue

        expected = expected_people[who]
        actual = result_people[who]

        if (
            actual.get("hours") == expected["hours"]
            and actual.get("overtime") == expected["overtime"]
            and actual.get("days") == expected["days"]
        ):
            emit(
                "M-APP",
                "APP.PERSON.SUMMARY",
                "c-1",
                level="INFO",
                req=["REQ-0002", "REQ-0003", "REQ-0004", "REQ-0005"],
                detail={
                    "case": case,
                    "who": who,
                    "hours": actual["hours"],
                    "overtime": actual["overtime"],
                    "days": actual["days"],
                },
            )

            for day in sorted(expected_acc[who]["day_hours"]):
                total = expected_acc[who]["day_hours"][day]
                day_overtime = max(0, total - norm)

                emit(
                    "M-APP",
                    "APP.DAY.SUMMARY",
                    "c-1",
                    level="INFO",
                    req=["REQ-0003"],
                    detail={
                        "case": case,
                        "who": who,
                        "day": day,
                        "total_hours": total,
                        "overtime": day_overtime,
                    },
                )


def solve(data):
    result = compute(data)
    prove(data, result)
    return result

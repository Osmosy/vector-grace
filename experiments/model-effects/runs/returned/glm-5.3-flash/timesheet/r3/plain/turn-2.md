<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 2130, "completion_tokens": 1068, "total_tokens": 3198, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 97}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0008535, "allowance": 0.0008535, "tokens": {"input": 2130, "output": 1068, "reasoning": 97, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
def solve(data: dict) -> dict:
    import itertools
    from src.log import emit

    norm = data.get("norm", 0)
    records = data.get("records", [])

    people = {}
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

    # дневные суммы и переработки
    overtime_by_person = {}
    days_by_person = {}
    for (who, day) in sorted(day_totals.keys(), key=lambda k: (str(k[0]), k[1])):
        total = day_totals[(who, day)]
        overtime = max(0, total - norm)
        emit("M-APP", "APP.DAY.SUM", "c-1", level="INFO",
             req=["REQ-0003", "REQ-0004"],
             detail={"who": who, "day": day, "total": total, "overtime": overtime})
        overtime_by_person[who] = overtime_by_person.get(who, 0) + overtime
        days_by_person[who] = days_by_person.get(who, 0) + 1

    hours_by_person = {}
    for (who, _day), total in day_totals.items():
        hours_by_person[who] = hours_by_person.get(who, 0) + total

    result_people = {}
    for who in sorted(set(hours_by_person), key=str):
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
>>>

<<<FILE scenario.json
[
  {"norm": 8, "records": [{"who": "anna", "day": 1, "from": 9, "to": 18}]},
  {"norm": 8, "records": [
    {"who": "anna", "day": 1, "from": 9, "to": 18},
    {"who": "anna", "day": 1, "from": 19, "to": 20},
    {"who": "anna", "day": 2, "from": 9, "to": 12}
  ]},
  {"norm": 8, "records": [
    {"who": "bob", "day": 1, "from": 10, "to": 10},
    {"who": "bob", "day": 1, "from": 12, "to": 11},
    {"who": "bob", "day": 2, "from": 9, "to": 8}
  ]},
  {"norm": 8, "records": []},
  {"norm": 7, "records": [
    {"who": "carl", "day": 3, "from": 8, "to": 16},
    {"who": "carl", "day": 4, "from": 8, "to": 10},
    {"who": "carl", "day": 5, "from": 8, "to": 9}
  ]}
]
>>>

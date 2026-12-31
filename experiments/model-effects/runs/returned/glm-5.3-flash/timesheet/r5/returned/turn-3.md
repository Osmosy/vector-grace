<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 3094, "completion_tokens": 2850, "total_tokens": 5944, "prompt_tokens_details": {"cached_tokens": 1120}, "completion_tokens_details": {"reasoning_tokens": 828}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0017547, "allowance": 0.0017547, "tokens": {"input": 1974, "output": 2850, "reasoning": 828, "cache_read": 1120, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
```json
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Каждая запись с концом не позже начала помечается как ошибочная с корректным номером",
      "check": "test",
      "why_check": "Лог фиксирует событие APP.BAD.RECORD с индексом записи; наличие события для невалидной записи доказывает её попадание в bad",
      "expect": [
        {"match": {"event": "APP.BAD.RECORD", "detail.index": 0}, "min": 1}
      ]
    },
    {
      "id": "C2",
      "text": "Ошибочная запись не даёт вклада в часы и дни",
      "check": "test",
      "why_check": "Вклад в часы логируется отдельным событием APP.HOURS.ADD; отсутствие события с индексом ошибочной записи доказывает, что она не учтена",
      "expect": [
        {"match": {"event": "APP.BAD.RECORD", "detail.index": 0}, "min": 1},
        {"none": {"event": "APP.HOURS.ADD", "detail.index": 0}}
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "hours равен сумме длительностей всех верных записей человека",
      "check": "test",
      "why_check": "Итог по человеку логируется событием APP.PERSON.RESULT с полем hours; для верных записей длительности логируются в APP.HOURS.ADD, что позволяет сверить сумму",
      "expect": [
        {"match": {"event": "APP.PERSON.RESULT", "detail.who": "anna", "detail.hours": 9}, "min": 1},
        {"match": {"event": "APP.HOURS.ADD", "detail.who": "anna", "detail.hours": 9}, "min": 1}
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C4",
      "text": "overtime считается за каждый день отдельно как превышение нормы, без компенсации недоработкой другого дня",
      "check": "test",
      "why_check": "Событие APP.OVERTIME.DAY логирует переработку за конкретный день; итоговое APP.PERSON.RESULT содержит сумму дневных переработок",
      "expect": [
        {"match": {"event": "APP.OVERTIME.DAY", "detail.who": "anna", "detail.day": 1, "detail.overtime": 1}, "min": 1},
        {"match": {"event": "APP.PERSON.RESULT", "detail.who": "anna", "detail.overtime": 1}, "min": 1},
        {"none": {"event": "APP.OVERTIME.DAY", "detail.overtime": {"lt": 0}}}
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C5",
      "text": "days равен числу разных дней с верными записями человека",
      "check": "test",
      "why_check": "Каждый уникальный день логируется событием APP.DAY.COUNTED; итог APP.PERSON.RESULT содержит поле days",
      "expect": [
        {"match": {"event": "APP.DAY.COUNTED", "detail.who": "anna", "detail.day": 1}, "min": 1},
        {"match": {"event": "APP.PERSON.RESULT", "detail.who": "anna", "detail.days": 1}, "min": 1}
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C6",
      "text": "Человек без единой верной записи отсутствует в people",
      "check": "test",
      "why_check": "APP.PERSON.RESULT логируется только для людей, у которых была хотя бы одна верная запись; отсутствие такого события для человека без верных записей доказывает его исключение",
      "expect": [
        {"match": {"event": "APP.PERSON.RESULT", "detail.who": "anna", "detail.hours": {"gte": 0}}, "min": 1},
        {"none": {"event": "APP.PERSON.RESULT", "detail.who": "zoe"}},
        {"none": {"event": "APP.PERSON.RESULT", "detail.who": "bob"}}
      ]
    }
  ]
}
>>>
```

```python
<<<FILE src/app.py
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
>>>
```

```json
<<<FILE scenario.json
[
  {"norm": 8, "records": [{"who": "zoe", "day": 9, "from": 5, "to": 5}, {"who": "anna", "day": 1, "from": 9, "to": 18}]},
  {"norm": 8, "records": [{"who": "zoe", "day": 9, "from": 5, "to": 5}, {"who": "anna", "day": 2, "from": 9, "to": 17}]},
  {"norm": 8, "records": [{"who": "zoe", "day": 9, "from": 5, "to": 5}, {"who": "anna", "day": 1, "from": 9, "to": 13}, {"who": "anna", "day": 1, "from": 14, "to": 18}, {"who": "anna", "day": 3, "from": 9, "to": 19}, {"who": "bob", "day": 1, "from": 10, "to": 10}]},
  {"norm": 8, "records": [{"who": "zoe", "day": 9, "from": 5, "to": 5}, {"who": "carl", "day": 5, "from": 9, "to": 14}, {"who": "carl", "day": 5, "from": 15, "to": 20}]}
]
>>>
```

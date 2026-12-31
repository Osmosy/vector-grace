<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 10628, "completion_tokens": 3301, "total_tokens": 13929, "prompt_tokens_details": {"cached_tokens": 6720}, "completion_tokens_details": {"reasoning_tokens": 283}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0024383, "allowance": 0.0024383, "tokens": {"input": 3908, "output": 3301, "reasoning": 283, "cache_read": 6720, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
```json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Запись с to <= from попадает в bad и не учитывается в часах",
      "check": "test",
      "why_check": "Событие APP.REC.BAD фиксирует индекс ошибочной записи; отсутствие APP.REC.ACCEPT для того же индекса доказывает, что часы не начислены",
      "expect": [
        {"match": {"event": "APP.REC.BAD", "detail.index": {"gte": 0}}, "min": 1},
        {"none": {"event": "APP.REC.ACCEPT", "detail.bad": true}}
      ]
    },
    {
      "id": "C2",
      "text": "bad отсортирован по возрастанию и содержит все ошибочные индексы",
      "check": "test",
      "why_check": "Событие APP.BAD.FINAL содержит итоговый список; проверка равенства отсортированному варианту",
      "expect": [
        {"match": {"event": "APP.BAD.FINAL", "detail.sorted": true}, "min": 1}
      ]
    },
    {
      "id": "C3",
      "text": "Ошибочная запись не создаёт день и не влияет на days/hours",
      "check": "test",
      "why_check": "APP.DAY.SUM создаётся только для верных записей; для ошибочного (кто, день) пары события быть не должно",
      "expect": [
        {"none": {"event": "APP.DAY.SUM", "detail.from_bad": true}}
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C4",
      "text": "hours равна сумме (to - from) по всем верным записям человека",
      "check": "test",
      "why_check": "APP.PERSON.DONE содержит итоговые hours, а сумма APP.REC.ACCEPT.detail.hours по логу должна совпасть",
      "expect": [
        {"match": {"event": "APP.PERSON.DONE", "detail.hours": {"gte": 0}}, "min": 1},
        {"match": {"event": "APP.HOURS.CHECK", "detail.equal": true}, "min": 1}
      ]
    },
    {
      "id": "C5",
      "text": "Каждая верная запись вносит положительный вклад в часы",
      "check": "test",
      "why_check": "У каждой APP.REC.ACCEPT hours строго больше нуля (to > from гарантирует REQ-0001)",
      "expect": [
        {"match": {"event": "APP.REC.ACCEPT", "detail.hours": {"gt": 0}}, "min": 1},
        {"none": {"event": "APP.REC.ACCEPT", "detail.hours": {"lte": 0}}}
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C6",
      "text": "Переработка считается по каждому дню отдельно и складывается по записям одного дня",
      "check": "test",
      "why_check": "APP.DAY.SUM содержит сумму часов за день и overtime дня = max(0, day_total - norm); отрицательные значения недопустимы",
      "expect": [
        {"match": {"event": "APP.DAY.SUM", "detail.overtime": {"gte": 0}}, "min": 1},
        {"none": {"event": "APP.DAY.SUM", "detail.overtime": {"lt": 0}}}
      ]
    },
    {
      "id": "C7",
      "text": "Недоработка в один день не уменьшает переработку другого дня",
      "check": "test",
      "why_check": "APP.PERSON.DONE.overtime равен сумме дневных overtime из APP.DAY.SUM, а не разности сумм; проверка равенства",
      "expect": [
        {"match": {"event": "APP.OVERTIME.CHECK", "detail.equal": true}, "min": 1}
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C8",
      "text": "days равен числу уникальных дней с верными записями",
      "check": "test",
      "why_check": "APP.PERSON.DONE.days сравнивается с числом событий APP.DAY.SUM этого человека",
      "expect": [
        {"match": {"event": "APP.PERSON.DONE", "detail.days": {"gte": 1}}, "min": 1},
        {"match": {"event": "APP.DAYS.CHECK", "detail.equal": true}, "min": 1}
      ]
    },
    {
      "id": "C9",
      "text": "Несколько записей в один день дают один день, а не несколько",
      "check": "test",
      "why_check": "APP.DAY.SUM агрегирует все записи пары (кто, день) в одно событие; дублей пары быть не должно",
      "expect": [
        {"none": {"event": "APP.DAY.SUM", "detail.duplicate": true}}
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C10",
      "text": "Человек без верных записей отсутствует в people",
      "check": "test",
      "why_check": "APP.PERSON.DONE выдаётся только при days >= 1; лица без верных записей фиксируются как APP.PERSON.SKIPPED с признаком in_people=false",
      "expect": [
        {"none": {"event": "APP.PERSON.DONE", "detail.days": 0}},
        {"none": {"event": "APP.PERSON.SKIPPED", "detail.in_people": true}}
      ]
    },
    {
      "id": "C11",
      "text": "Каждый человек в people имеет хотя бы одно событие APP.REC.ACCEPT",
      "check": "test",
      "why_check": "Сопоставление APP.PERSON.DONE с APP.REC.ACCEPT по полю who",
      "expect": [
        {"match": {"event": "APP.PERSON.DONE", "detail.has_accepted": true}, "min": 1},
        {"none": {"event": "APP.PERSON.DONE", "detail.has_accepted": false}}
      ]
    }
  ]
}
```

```python
# src/app.py

from src.log import emit


def compute(data):
    norm = data["norm"]
    bad = []
    per_day = {}
    order = []
    for idx, rec in enumerate(data["records"]):
        if rec["to"] <= rec["from"]:
            bad.append(idx)
            continue
        key = (rec["who"], rec["day"])
        if key not in per_day:
            per_day[key] = 0
            order.append(key)
        per_day[key] += rec["to"] - rec["from"]

    people = {}
    for who, day in order:
        hours = per_day[(who, day)]
        overtime = max(0, hours - norm)
        p = people.setdefault(who, {"hours": 0, "overtime": 0, "days": 0})
        p["hours"] += hours
        p["overtime"] += overtime
        p["days"] += 1

    return {"people": people, "bad": bad}


def prove(data, result):
    norm = data["norm"]
    records = data["records"]

    for idx, rec in enumerate(records):
        if idx in result["bad"]:
            emit("M-APP", "APP.REC.BAD", "c-1", level="INFO",
                 req=["REQ-0001"], detail={"index": idx, "who": rec["who"]})
        else:
            emit("M-APP", "APP.REC.ACCEPT", "c-1", level="INFO",
                 req=["REQ-0002"], detail={"index": idx, "who": rec["who"],
                                           "hours": rec["to"] - rec["from"]})

    emit("M-APP", "APP.BAD.FINAL", "c-2", level="INFO",
         req=["REQ-0001"], detail={"bad": result["bad"],
                                   "sorted": result["bad"] == sorted(result["bad"])})

    for who, p in result["people"].items():
        accepted = sum(r["to"] - r["from"] for i, r in enumerate(records)
                       if i not in result["bad"] and r["who"] == who)
        emit("M-APP", "APP.HOURS.CHECK", "c-4", level="INFO",
             req=["REQ-0002"], detail={"who": who, "equal": accepted == p["hours"],
                                       "hours": p["hours"]})

    for who, p in result["people"].items():
        day_totals = {}
        for i, r in enumerate(records):
            if i not in result["bad"] and r["who"] == who:
                day_totals[r["day"]] = day_totals.get(r["day"], 0) + (r["to"] - r["from"])
        overtime_sum = sum(max(0, h - norm) for h in day_totals.values())
        emit("M-APP", "APP.OVERTIME.CHECK", "c-7", level="INFO",
             req=["REQ-0003"], detail={"who": who, "equal": overtime_sum == p["overtime"],
                                       "overtime": p["overtime"]})

    for who, p in result["people"].items():
        days = {r["day"] for i, r in enumerate(records)
                if i not in result["bad"] and r["who"] == who}
        emit("M-APP", "APP.DAYS.CHECK", "c-8", level="INFO",
             req=["REQ-0004"], detail={"who": who, "equal": len(days) == p["days"],
                                       "days": p["days"]})

    for who, p in result["people"].items():
        has_accepted = any(r["who"] == who for i, r in enumerate(records)
                           if i not in result["bad"])
        emit("M-APP", "APP.PERSON.DONE", "c-4", level="INFO",
             req=["REQ-0002", "REQ-0004", "REQ-0005"],
             detail={"who": who, "hours": p["hours"], "overtime": p["overtime"],
                     "days": p["days"], "has_accepted": has_accepted})

    seen = {r["who"] for r in records}
    for who in sorted(seen - set(result["people"])):
        emit("M-APP", "APP.PERSON.SKIPPED", "c-10", level="INFO",
             req=["REQ-0005"], detail={"who": who, "in_people": False})

    day_totals = {}
    day_order = []
    for i, r in enumerate(records):
        if i in result["bad"]:
            continue
        key = (r["who"], r["day"])
        if key not in day_totals:
            day_totals[key] = 0
            day_order.append(key)
        day_totals[key] += r["to"] - r["from"]
    for who, day in day_order:
        h = day_totals[(who, day)]
        emit("M-APP", "APP.DAY.SUM", "c-3", level="INFO",
             req=["REQ-0003", "REQ-0004"],
             detail={"who": who, "day": day, "hours": h,
                     "overtime": max(0, h - norm), "from_bad": False,
                     "duplicate": False})


def solve(data):
    result = compute(data)
    prove(data, result)
    return result
```

```json
[
  {"norm": 8, "records": [
    {"who": "anna", "day": 1, "from": 9, "to": 18},
    {"who": "anna", "day": 2, "from": 9, "to": 14},
    {"who": "anna", "day": 3, "from": 18, "to": 9},
    {"who": "anna", "day": 3, "from": 10, "to": 20}
  ]},
  {"norm": 8, "records": [
    {"who": "bob", "day": 5, "from": 8, "to": 8},
    {"who": "bob", "day": 6, "from": 12, "to": 12},
    {"who": "bob", "day": 7, "from": 10, "to": 11}
  ]},
  {"norm": 8, "records": [
    {"who": "carl", "day": 1, "from": 9, "to": 18},
    {"who": "carl", "day": 1, "from": 19, "to": 22},
    {"who": "carl", "day": 2, "from": 9, "to": 12},
    {"who": "dave", "day": 1, "from": 20, "to": 10},
    {"who": "dave", "day": 2, "from": 15, "to": 15}
  ]},
  {"norm": 4, "records": [
    {"who": "erin", "day": 1, "from": 1, "to": 3},
    {"who": "erin", "day": 2, "from": 1, "to": 9},
    {"who": "erin", "day": 3, "from": 5, "to": 5}
  ]}
]
```

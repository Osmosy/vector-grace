<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 2982, "completion_tokens": 2213, "total_tokens": 5195, "prompt_tokens_details": {"cached_tokens": 1120}, "completion_tokens_details": {"reasoning_tokens": 265}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0014194, "allowance": 0.0014194, "tokens": {"input": 1862, "output": 2213, "reasoning": 265, "cache_read": 1120, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
```json
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Запись с концом не позже начала помечается ошибочной: в логе есть событие APP.REC_BAD с её номером",
      "check": "test",
      "why_check": "номер ошибочной записи фиксируется в момент отбраковки и виден в логе",
      "expect": [
        {"match": {"event": "APP.REC_BAD", "detail.index": 0}, "min": 1}
      ]
    },
    {
      "id": "C2",
      "text": "Ошибочная запись не попадает в подсчёт: нет события APP.REC_ACCEPTED с её номером",
      "check": "test",
      "why_check": "учёт часов и дней идёт только через APP.REC_ACCEPTED, отсутствие события для номера 0 доказывает, что запись не учтена",
      "expect": [
        {"none": {"event": "APP.REC_ACCEPTED", "detail.index": 0}}
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "hours равен сумме часов по верным записям (9 = 18 - 9)",
      "check": "test",
      "why_check": "итоговые часы человека пишутся в APP.PERSON и сравнимы с суммой входных записей",
      "expect": [
        {"match": {"event": "APP.PERSON", "detail.who": "anna", "detail.hours": 9}, "min": 1}
      ]
    },
    {
      "id": "C4",
      "text": "hours не превышает сумму верных записей",
      "check": "test",
      "why_check": "если бы ошибочная или лишняя запись попала в сумму, hours был бы больше 9",
      "expect": [
        {"none": {"event": "APP.PERSON", "detail.who": "anna", "detail.hours": {"gt": 9}}}
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C5",
      "text": "overtime за день 1 равен 1 (9 часов минус норма 8)",
      "check": "test",
      "why_check": "переработка за каждый день фиксируется отдельным событием APP.OVERTIME",
      "expect": [
        {"match": {"event": "APP.OVERTIME", "detail.who": "anna", "detail.day": 1, "detail.overtime": 1}, "min": 1}
      ]
    },
    {
      "id": "C6",
      "text": "для дня 1 нет иного значения overtime (записи за день складываются до единственного итога)",
      "check": "test",
      "why_check": "любое значение кроме 1 означало бы двойной счёт или игнорирование части записей",
      "expect": [
        {"none": {"event": "APP.OVERTIME", "detail.who": "anna", "detail.day": 1, "detail.overtime": {"ne": 1}}}
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C7",
      "text": "days равен числу разных дней с верными записями (1)",
      "check": "test",
      "why_check": "число отработанных дней пишется в APP.PERSON",
      "expect": [
        {"match": {"event": "APP.PERSON", "detail.who": "anna", "detail.days": 1}, "min": 1}
      ]
    },
    {
      "id": "C8",
      "text": "нет иного значения days у человека",
      "check": "test",
      "why_check": "дублирование дня или лишний день дали бы значение, отличное от 1",
      "expect": [
        {"none": {"event": "APP.PERSON", "detail.who": "anna", "detail.days": {"ne": 1}}}
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C9",
      "text": "человек с верными записями присутствует в people",
      "check": "test",
      "why_check": "наличие APP.PERSON для anna доказывает включение в people",
      "expect": [
        {"match": {"event": "APP.PERSON", "detail.who": "anna"}, "min": 1}
      ]
    },
    {
      "id": "C10",
      "text": "человек без верных записей не создаёт записи в people",
      "check": "test",
      "why_check": "APP.PERSON создаётся только при наличии хотя бы одной верной записи: нулевые hours или days в логе невозможны",
      "expect": [
        {"none": {"event": "APP.PERSON", "detail.hours": 0}},
        {"none": {"event": "APP.PERSON", "detail.days": 0}}
      ]
    }
  ]
}
>>>
```

```python
<<<FILE src/app.py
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
>>>
```

```json
<<<FILE scenario.json
[
  {
    "norm": 8,
    "records": [
      {"who": "anna", "day": 1, "from": 18, "to": 9},
      {"who": "anna", "day": 1, "from": 9, "to": 18}
    ]
  },
  {
    "norm": 8,
    "records": [
      {"who": "bob", "day": 1, "from": 18, "to": 9},
      {"who": "bob", "day": 2, "from": 10, "to": 10}
    ]
  },
  {
    "norm": 8,
    "records": [
      {"who": "carl", "day": 1, "from": 18, "to": 9},
      {"who": "carl", "day": 1, "from": 9, "to": 14},
      {"who": "carl", "day": 1, "from": 14, "to": 18},
      {"who": "carl", "day": 2, "from": 9, "to": 12}
    ]
  }
]
>>>
```

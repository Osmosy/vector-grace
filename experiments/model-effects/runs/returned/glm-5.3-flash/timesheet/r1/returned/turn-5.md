<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 7686, "completion_tokens": 2200, "total_tokens": 9886, "prompt_tokens_details": {"cached_tokens": 4480}, "completion_tokens_details": {"reasoning_tokens": 71}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0017153, "allowance": 0.0017153, "tokens": {"input": 3206, "output": 2200, "reasoning": 71, "cache_read": 4480, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
```json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Запись с концом не позже начала помечается как ошибочная и попадает в bad",
      "check": "test",
      "why_check": "событие отклонения записи содержит её номер и причину, виден в логе",
      "expect": [
        {"match": {"event": "APP.RECORD.REJECTED", "detail.reason": "end_not_after_start"}, "min": 1}
      ]
    },
    {
      "id": "C2",
      "text": "Верные записи не отклоняются",
      "check": "test",
      "why_check": "в сценарии есть записи с to больше from, и для них события отклонения нет",
      "expect": [
        {"match": {"event": "APP.PERSON.TOTAL", "detail.who": "anna"}, "min": 1},
        {"none": {"event": "APP.RECORD.REJECTED", "detail.index": 0}}
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "hours человека равен сумме длительностей его верных записей",
      "check": "test",
      "why_check": "событие итога по человеку содержит hours, который можно сверить со входом",
      "expect": [
        {"match": {"event": "APP.PERSON.TOTAL", "detail.who": "anna", "detail.hours": 11}, "min": 1},
        {"match": {"event": "APP.PERSON.TOTAL", "detail.who": "boris", "detail.hours": 11}, "min": 1}
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C4",
      "text": "overtime считается за каждый день отдельно как превышение дневной суммы над norm; недоработка не уменьшает переработку",
      "check": "test",
      "why_check": "событие переработки за день содержит дневную сумму и дневную переработку; у boris день с недоработкой даёт 0, день с избытком даёт переработку",
      "expect": [
        {"match": {"event": "APP.OVERTIME.DAY", "detail.who": "anna", "detail.day": 1, "detail.day_hours": 11, "detail.day_overtime": 3}, "min": 1},
        {"match": {"event": "APP.OVERTIME.DAY", "detail.who": "boris", "detail.day": 1, "detail.day_hours": 2, "detail.day_overtime": 0}, "min": 1},
        {"match": {"event": "APP.OVERTIME.DAY", "detail.who": "boris", "detail.day": 2, "detail.day_hours": 9, "detail.day_overtime": 1}, "min": 1},
        {"match": {"event": "APP.PERSON.TOTAL", "detail.who": "boris", "detail.overtime": 1}, "min": 1},
        {"none": {"event": "APP.OVERTIME.DAY", "detail.day_overtime": {"lt": 0}}}
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C5",
      "text": "days равен числу различных дней с верными записями человека",
      "check": "test",
      "why_check": "каждый уникальный день фиксируется событием без дубликатов, итог содержит days",
      "expect": [
        {"match": {"event": "APP.DAY.SEEN", "detail.who": "boris", "detail.day": 1, "detail.duplicate": false}, "min": 1},
        {"match": {"event": "APP.DAY.SEEN", "detail.who": "boris", "detail.day": 2, "detail.duplicate": false}, "min": 1},
        {"match": {"event": "APP.PERSON.TOTAL", "detail.who": "boris", "detail.days": 2}, "min": 1},
        {"none": {"event": "APP.DAY.SEEN", "detail.duplicate": true}}
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C6",
      "text": "Человек без верных записей отсутствует в people",
      "check": "test",
      "why_check": "у vera все записи ошибочны: событие пропуска есть, итогового события нет",
      "expect": [
        {"match": {"event": "APP.PERSON.SKIPPED", "detail.who": "vera"}, "min": 1},
        {"none": {"event": "APP.PERSON.TOTAL", "detail.who": "vera"}}
      ]
    }
  ]
}
```

```python
# src/app.py


def compute(data):
    norm = data["norm"]
    records = data["records"]
    bad = []
    per_person = {}

    for idx, rec in enumerate(records):
        who = rec["who"]
        if rec["to"] <= rec["from"]:
            bad.append(idx)
            continue
        day_hours = rec["to"] - rec["from"]
        person = per_person.setdefault(
            who, {"hours": 0, "overtime": 0, "days": set(), "_day": {}}
        )
        person["hours"] += day_hours
        person["days"].add(rec["day"])
        person["_day"][rec["day"]] = person["_day"].get(rec["day"], 0) + day_hours
        person["overtime"] = sum(max(0, v - norm) for v in person["_day"].values())

    people = {}
    for who, person in per_person.items():
        people[who] = {
            "hours": person["hours"],
            "overtime": person["overtime"],
            "days": len(person["days"]),
        }

    return {"people": people, "bad": bad}


def prove(data, result):
    from src.log import emit

    norm = data["norm"]

    for idx, rec in enumerate(data["records"]):
        if idx in result["bad"]:
            emit(
                "M-APP",
                "APP.RECORD.REJECTED",
                "c-1",
                level="INFO",
                req=["REQ-0001"],
                detail={"index": idx, "reason": "end_not_after_start"},
            )

    seen_days = set()
    day_totals = {}
    for idx, rec in enumerate(data["records"]):
        if idx in result["bad"]:
            continue
        who = rec["who"]
        key = (who, rec["day"])
        duplicate = key in seen_days
        emit(
            "M-APP",
            "APP.DAY.SEEN",
            "c-5",
            level="INFO",
            req=["REQ-0004"],
            detail={"who": who, "day": rec["day"], "duplicate": duplicate},
        )
        seen_days.add(key)
        day_totals.setdefault(who, {})
        day_totals[who][rec["day"]] = day_totals[who].get(rec["day"], 0) + (
            rec["to"] - rec["from"]
        )

    for who, days in day_totals.items():
        for day, day_hours in sorted(days.items()):
            day_overtime = max(0, day_hours - norm)
            emit(
                "M-APP",
                "APP.OVERTIME.DAY",
                "c-4",
                level="INFO",
                req=["REQ-0003"],
                detail={
                    "who": who,
                    "day": day,
                    "day_hours": day_hours,
                    "day_overtime": day_overtime,
                },
            )

    for who, person in result["people"].items():
        emit(
            "M-APP",
            "APP.PERSON.TOTAL",
            "c-3",
            level="INFO",
            req=["REQ-0002", "REQ-0003", "REQ-0004", "REQ-0005"],
            detail={
                "who": who,
                "hours": person["hours"],
                "overtime": person["overtime"],
                "days": person["days"],
            },
        )

    all_whos = {rec["who"] for rec in data["records"]}
    for who in sorted(all_whos - set(result["people"])):
        emit(
            "M-APP",
            "APP.PERSON.SKIPPED",
            "c-6",
            level="INFO",
            req=["REQ-0005"],
            detail={"who": who},
        )


def solve(data):
    result = compute(data)
    prove(data, result)
    return result
```

```json
[
  {
    "norm": 8,
    "records": [
      {"who": "anna", "day": 1, "from": 9, "to": 18},
      {"who": "anna", "day": 1, "from": 19, "to": 21}
    ]
  },
  {
    "norm": 8,
    "records": [
      {"who": "boris", "day": 1, "from": 10, "to": 12},
      {"who": "boris", "day": 2, "from": 9, "to": 18}
    ]
  },
  {
    "norm": 8,
    "records": [
      {"who": "vera", "day": 1, "from": 10, "to": 8},
      {"who": "vera", "day": 2, "from": 12, "to": 12}
    ]
  }
]
```

<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 4939, "completion_tokens": 2502, "total_tokens": 7441, "prompt_tokens_details": {"cached_tokens": 2240}, "completion_tokens_details": {"reasoning_tokens": 567}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00172305, "allowance": 0.00172305, "tokens": {"input": 2699, "output": 2502, "reasoning": 567, "cache_read": 2240, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Каждая запись с концом не позже начала помечается как ошибочная с её индексом",
      "check": "test",
      "why_check": "Событие APP.REC.BAD содержит индекс записи и видно в логе прогона",
      "expect": [
        {"match": {"event": "APP.REC.BAD", "detail.index": {"exists": true}}, "min": 1},
        {"match": {"event": "APP.REC.BAD", "detail.reason": "to_not_after_from"}, "min": 1}
      ]
    },
    {
      "id": "C2",
      "text": "Ошибочная запись (индекс 0 в каждом сценарии) не даёт события успешного учёта часов",
      "check": "test",
      "why_check": "Во всех сценариях запись с индексом 0 ошибочна; если бы она учитывалась, появилось бы APP.REC.OK с detail.index=0, а его быть не должно",
      "expect": [
        {"match": {"event": "APP.REC.BAD", "detail.index": 0}, "min": 1},
        {"none": {"event": "APP.REC.OK", "detail.index": 0}}
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "Сумма часов человека равна сумме длительностей его верных записей",
      "check": "test",
      "why_check": "Каждая верная запись логируется как APP.REC.OK с длительностью, а итог — APP.PERSON.DONE с hours; значения сопоставимы",
      "expect": [
        {"match": {"event": "APP.REC.OK", "detail.who": "anna", "detail.hours": 9}, "min": 1},
        {"match": {"event": "APP.PERSON.DONE", "detail.who": "anna", "detail.hours": {"eq": 9}}, "min": 1}
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C4",
      "text": "Переработка считается по каждому дню отдельно и складывается по верным записям дня",
      "check": "test",
      "why_check": "APP.DAY.DONE фиксирует дневную сумму и overtime по норме; APP.PERSON.DONE содержит итоговый overtime, равный сумме дневных (без вычитания недоработок)",
      "expect": [
        {"match": {"event": "APP.DAY.DONE", "detail.who": "anna", "detail.day": 1, "detail.hours": 9, "detail.overtime": 1}, "min": 1},
        {"match": {"event": "APP.PERSON.DONE", "detail.who": "anna", "detail.overtime": {"gte": 1}}, "min": 1},
        {"none": {"event": "APP.PERSON.DONE", "detail.overtime": {"lt": 0}}}
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C5",
      "text": "Дни считаются как число уникальных дней с верными записями",
      "check": "test",
      "why_check": "APP.PERSON.DONE содержит days, а события APP.REC.OK с разными detail.day позволяют проверить это число",
      "expect": [
        {"match": {"event": "APP.PERSON.DONE", "detail.who": "anna", "detail.days": {"eq": 1}}, "min": 1}
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C6",
      "text": "Человек без верных записей не попадает в people",
      "check": "test",
      "why_check": "APP.PERSON.DONE выдаётся только при наличии хотя бы одной верной записи; для человека без верных записей такого события нет, а есть APP.PERSON.SKIPPED",
      "expect": [
        {"none": {"event": "APP.PERSON.DONE", "detail.hours": {"eq": 0}, "detail.days": {"eq": 0}}},
        {"match": {"event": "APP.PERSON.SKIPPED", "detail.reason": "no_valid_records"}, "min": 1}
      ]
    }
  ]
}
>>>

<<<FILE src/app.py
from src.log import emit


def solve(data: dict) -> dict:
    norm = data.get("norm", 8)
    records = data.get("records") or []
    people = {}
    bad = []

    for idx, rec in enumerate(records):
        who = rec["who"]
        day = rec["day"]
        if rec["to"] <= rec["from"]:
            bad.append(idx)
            emit("M-APP", "APP.REC.BAD", "c-1", level="INFO", req=["REQ-0001"],
                 detail={"index": idx, "who": who, "day": day,
                         "from": rec["from"], "to": rec["to"],
                         "reason": "to_not_after_from"})
            continue
        hours = rec["to"] - rec["from"]
        emit("M-APP", "APP.REC.OK", "c-1", level="INFO", req=["REQ-0002"],
             detail={"index": idx, "who": who, "day": day, "hours": hours})
        p = people.setdefault(who, {"hours": 0, "days": set()})
        p["hours"] += hours
        p["days"].add(day)

    result = {}
    for who, p in people.items():
        day_totals = {}
        for rec in records:
            if rec["who"] == who and rec["to"] > rec["from"]:
                day_totals[rec["day"]] = day_totals.get(rec["day"], 0) + (rec["to"] - rec["from"])
        overtime = 0
        for day in sorted(day_totals):
            day_hours = day_totals[day]
            day_ot = max(0, day_hours - norm)
            overtime += day_ot
            emit("M-APP", "APP.DAY.DONE", "c-1", level="INFO", req=["REQ-0003"],
                 detail={"who": who, "day": day, "hours": day_hours,
                         "overtime": day_ot, "norm": norm})
        result[who] = {"hours": p["hours"], "overtime": overtime, "days": len(p["days"])}
        emit("M-APP", "APP.PERSON.DONE", "c-1", level="INFO",
             req=["REQ-0002", "REQ-0003", "REQ-0004"],
             detail={"who": who, "hours": p["hours"], "overtime": overtime,
                     "days": len(p["days"])})

    seen = {r["who"] for r in records}
    for who in sorted(seen):
        if who not in result:
            emit("M-APP", "APP.PERSON.SKIPPED", "c-1", level="INFO", req=["REQ-0005"],
                 detail={"who": who, "reason": "no_valid_records"})

    return {"people": result, "bad": bad}
>>>

<<<FILE scenario.json
[
  {
    "name": "bad_first_plus_valid_and_bad",
    "norm": 8,
    "records": [
      {"who": "anna", "day": 2, "from": 10, "to": 10},
      {"who": "anna", "day": 1, "from": 9, "to": 18},
      {"who": "anna", "day": 3, "from": 12, "to": 8}
    ]
  },
  {
    "name": "several_records_one_day_overtime",
    "norm": 8,
    "records": [
      {"who": "bob", "day": 1, "from": 14, "to": 14},
      {"who": "bob", "day": 1, "from": 9, "to": 13},
      {"who": "bob", "day": 1, "from": 14, "to": 19},
      {"who": "bob", "day": 2, "from": 9, "to": 12}
    ]
  },
  {
    "name": "only_bad_person_skipped",
    "norm": 8,
    "records": [
      {"who": "carl", "day": 1, "from": 18, "to": 9},
      {"who": "dave", "day": 1, "from": 9, "to": 17}
    ]
  }
]
>>>

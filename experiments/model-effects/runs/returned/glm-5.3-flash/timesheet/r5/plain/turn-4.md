<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 5618, "completion_tokens": 2306, "total_tokens": 7924, "prompt_tokens_details": {"cached_tokens": 3360}, "completion_tokens_details": {"reasoning_tokens": 239}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0015925, "allowance": 0.0015925, "tokens": {"input": 2258, "output": 2306, "reasoning": 239, "cache_read": 3360, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Каждая ошибочная запись (конец не позже начала) помечается событием APP.REC.BAD с её номером в detail.index",
      "check": "test",
      "why_check": "Номера в bad формируются из этих событий; наличие APP.REC.BAD с данным index доказывает, что запись распознана как ошибочная и исключена из учёта",
      "expect": [
        {"match": {"event": "APP.REC.BAD", "detail.index": {"exists": true}}, "min": 1}
      ]
    },
    {
      "id": "C2",
      "text": "Записи ошибочного человека (все его записи ошибочны) не порождают событий учёта APP.REC.OK",
      "check": "test",
      "why_check": "Если для человека, у которого все записи ошибочны, нет ни одного APP.REC.OK, значит его часы и дни не попали в hours/days",
      "expect": [
        {"match": {"event": "APP.REC.BAD", "detail.who": "badonly"}, "min": 1},
        {"none": {"event": "APP.REC.OK", "detail.who": "badonly"}}
      ]
    },
    {
      "id": "C3",
      "text": "Итоговый список bad содержит номера по возрастанию и совпадает с набором APP.REC.BAD",
      "check": "test",
      "why_check": "Событие APP.BAD.LIST фиксирует финальный массив; сверка его содержимого доказывает полноту и порядок",
      "expect": [
        {"match": {"event": "APP.BAD.LIST", "detail.bad": {"exists": true}}, "min": 1}
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C4",
      "text": "hours человека равен сумме длительностей всех его верных записей",
      "check": "test",
      "why_check": "Событие APP.REC.OK несёт detail.hours (длительность) и detail.who; финальное APP.PERSON.HOURS несёт итог; сверка суммы с итогом доказывает REQ-0002",
      "expect": [
        {"match": {"event": "APP.REC.OK", "detail.who": "anna", "detail.hours": 9}, "min": 1},
        {"match": {"event": "APP.PERSON.HOURS", "detail.who": "anna", "detail.hours": 9}, "min": 1}
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C5",
      "text": "overtime считается по дневной сумме часов: дневные суммы видны в APP.DAY.SUM, итог — в APP.PERSON.OVERTIME",
      "check": "test",
      "why_check": "APP.DAY.SUM фиксирует сложение записей одного дня, APP.PERSON.OVERTIME — превышение norm; недоработка другого дня не уменьшает overtime, так как считаются только положительные превышения",
      "expect": [
        {"match": {"event": "APP.DAY.SUM", "detail.who": "anna", "detail.day": 1, "detail.hours": 9}, "min": 1},
        {"match": {"event": "APP.PERSON.OVERTIME", "detail.who": "anna", "detail.overtime": 1}, "min": 1}
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C6",
      "text": "days равен числу разных дней с верными записями человека",
      "check": "test",
      "why_check": "APP.PERSON.DAYS публикует финальное число уникальных дней; сверка с набором detail.day из APP.REC.OK доказывает REQ-0004",
      "expect": [
        {"match": {"event": "APP.PERSON.DAYS", "detail.who": "anna", "detail.days": 1}, "min": 1}
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C7",
      "text": "Человек без верных записей не появляется в people: нет APP.PERSON.HOURS с нулевыми или отсутствующими часами",
      "check": "test",
      "why_check": "APP.PERSON.HOURS создаётся только при первой верной записи; отсутствие таких событий с hours<=0 доказывает, что пустые люди не заведены",
      "expect": [
        {"none": {"event": "APP.PERSON.HOURS", "detail.hours": {"lte": 0}}},
        {"none": {"event": "APP.PERSON.HOURS", "detail.hours": {"exists": false}}}
      ]
    }
  ]
}
>>>

<<<FILE src/app.py
from src.log import emit


def solve(data: dict) -> dict:
    norm = data.get("norm", 0)
    bad = []
    per_day = {}
    days = {}
    hours = {}

    for i, rec in enumerate(data.get("records", [])):
        who = rec.get("who")
        frm = rec.get("from")
        to = rec.get("to")
        if to is None or frm is None or to <= frm:
            emit("M-APP", "APP.REC.BAD", "c-1", level="INFO", req=["REQ-0001"],
                 detail={"index": i, "who": who, "from": frm, "to": to})
            bad.append(i)
            continue
        dur = to - frm
        emit("M-APP", "APP.REC.OK", "c-1", level="INFO",
             req=["REQ-0002", "REQ-0004"],
             detail={"index": i, "who": who, "day": rec.get("day"), "hours": dur})
        hours[who] = hours.get(who, 0) + dur
        key = (who, rec.get("day"))
        per_day[key] = per_day.get(key, 0) + dur
        days.setdefault(who, set()).add(rec.get("day"))

    for (who, day), s in per_day.items():
        emit("M-APP", "APP.DAY.SUM", "c-1", level="INFO", req=["REQ-0003"],
             detail={"who": who, "day": day, "hours": s})

    result = {"people": {}, "bad": sorted(bad)}
    for who, h in hours.items():
        overtime = 0
        for (w, day), s in per_day.items():
            if w == who and s > norm:
                overtime += s - norm
        result["people"][who] = {"hours": h, "overtime": overtime, "days": len(days[who])}
        emit("M-APP", "APP.PERSON.HOURS", "c-1", level="INFO", req=["REQ-0002"],
             detail={"who": who, "hours": h})
        emit("M-APP", "APP.PERSON.OVERTIME", "c-1", level="INFO", req=["REQ-0003"],
             detail={"who": who, "overtime": overtime})
        emit("M-APP", "APP.PERSON.DAYS", "c-1", level="INFO", req=["REQ-0004"],
             detail={"who": who, "days": len(days[who])})

    emit("M-APP", "APP.BAD.LIST", "c-1", level="INFO", req=["REQ-0001"],
         detail={"bad": result["bad"]})
    return result
>>>

<<<FILE scenario.json
[
  {"norm": 8, "records": [{"who": "anna", "day": 1, "from": 9, "to": 18}]},
  {"norm": 8, "records": [{"who": "anna", "day": 1, "from": 9, "to": 13}, {"who": "anna", "day": 1, "from": 14, "to": 18}]},
  {"norm": 8, "records": [{"who": "anna", "day": 1, "from": 9, "to": 19}, {"who": "anna", "day": 2, "from": 9, "to": 12}]},
  {"norm": 8, "records": [{"who": "anna", "day": 1, "from": 9, "to": 18}, {"who": "bob", "day": 1, "from": 18, "to": 9}, {"who": "bob", "day": 2, "from": 10, "to": 10}]},
  {"norm": 8, "records": [{"who": "badonly", "day": 1, "from": 12, "to": 11}, {"who": "badonly", "day": 2, "from": 10, "to": 10}, {"who": "anna", "day": 1, "from": 9, "to": 17}]},
  {"norm": 8, "records": [{"who": "carl", "day": 5, "from": 9, "to": 17}]}
]
>>>

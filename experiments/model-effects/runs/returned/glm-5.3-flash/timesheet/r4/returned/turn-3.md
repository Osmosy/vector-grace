<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 3704, "completion_tokens": 3141, "total_tokens": 6845, "prompt_tokens_details": {"cached_tokens": 2240}, "completion_tokens_details": {"reasoning_tokens": 583}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0018573, "allowance": 0.0018573, "tokens": {"input": 1464, "output": 3141, "reasoning": 583, "cache_read": 2240, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Запись с концом не позже начала помечается как ошибочная с её номером",
      "check": "test",
      "why_check": "событие APP.REC.BAD содержит индекс записи и границы, по нему видно, что именно эта запись попала в bad",
      "expect": [
        {"match": {"event": "APP.REC.BAD", "detail.index": 0, "detail.from": 18, "detail.to": 9}, "min": 1}
      ]
    },
    {
      "id": "C2",
      "text": "Ошибочная запись не даёт вклада в часы и дни",
      "check": "test",
      "why_check": "в кейсе, где у единственного человека bob одна плохая запись, события APP.PERSON.HOURS и APP.PERSON.DAYS для bob отсутствуют — он не попал в people",
      "expect": [
        {"match": {"event": "APP.REC.BAD", "detail.index": 0, "detail.who": "bob"}, "min": 1},
        {"none": {"event": "APP.PERSON.HOURS", "detail.who": "bob"}},
        {"none": {"event": "APP.PERSON.DAYS", "detail.who": "bob"}}
      ]
    },
    {
      "id": "C3",
      "text": "Верная запись не попадает в bad",
      "check": "test",
      "why_check": "итоговое событие APP.SUMMARY содержит итоговый список bad из ответа; в кейсе из одной верной записи он пуст",
      "expect": [
        {"match": {"event": "APP.SUMMARY", "detail.bad": []}, "min": 1}
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C4",
      "text": "hours равен сумме длительностей всех верных записей человека",
      "check": "test",
      "why_check": "событие APP.PERSON.HOURS фиксирует итоговую сумму из ответа; в кейсе 9-18 это 9",
      "expect": [
        {"match": {"event": "APP.PERSON.HOURS", "detail.who": "anna", "detail.hours": 9}, "min": 1}
      ]
    },
    {
      "id": "C5",
      "text": "Несколько верных записей одного человека складываются",
      "check": "test",
      "why_check": "две записи за день дают сумму длительностей 5+6=11, а не последнюю или первую",
      "expect": [
        {"match": {"event": "APP.PERSON.HOURS", "detail.who": "anna", "detail.hours": 11}, "min": 1}
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C6",
      "text": "overtime считается по каждому дню отдельно как сумма часов минус norm",
      "check": "test",
      "why_check": "событие APP.DAY.OVERTIME содержит день, дневную сумму и переработку; в кейсе 9-18 при norm 8 это 9 часов и 1 час переработки",
      "expect": [
        {"match": {"event": "APP.DAY.OVERTIME", "detail.who": "anna", "detail.day": 1, "detail.day_hours": 9, "detail.overtime": 1}, "min": 1}
      ]
    },
    {
      "id": "C7",
      "text": "Недоработка в один день не уменьшает переработку другого дня",
      "check": "test",
      "why_check": "в кейсе с днём 10 часов (переработка 2) и днём 7 часов (недоработка, overtime 0) итоговый overtime равен 2, а не 1",
      "expect": [
        {"match": {"event": "APP.DAY.OVERTIME", "detail.who": "anna", "detail.day": 1, "detail.overtime": 2}, "min": 1},
        {"match": {"event": "APP.DAY.OVERTIME", "detail.who": "anna", "detail.day": 2, "detail.overtime": 0}, "min": 1},
        {"match": {"event": "APP.PERSON.OVERTIME", "detail.who": "anna", "detail.overtime": 2}, "min": 1}
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C8",
      "text": "days равен числу разных дней с верными записями",
      "check": "test",
      "why_check": "в кейсе с двумя верными записями за один день APP.PERSON.DAYS даёт days=1, а не 2",
      "expect": [
        {"match": {"event": "APP.PERSON.DAYS", "detail.who": "anna", "detail.days": 1}, "min": 1}
      ]
    },
    {
      "id": "C9",
      "text": "Работа в двух разных днях даёт days=2",
      "check": "test",
      "why_check": "событие APP.PERSON.DAYS отражает число уникальных дней, а не записей",
      "expect": [
        {"match": {"event": "APP.PERSON.DAYS", "detail.who": "anna", "detail.days": 2}, "min": 1}
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C10",
      "text": "Человек, у которого все записи ошибочны, отсутствует в people",
      "check": "test",
      "why_check": "в кейсе, где у единственного человека bob одна плохая запись, для bob нет ни APP.PERSON.ACCEPTED, ни APP.PERSON.HOURS, ни APP.PERSON.DAYS — он не попал в итог",
      "expect": [
        {"match": {"event": "APP.REC.BAD", "detail.who": "bob"}, "min": 1},
        {"none": {"event": "APP.PERSON.ACCEPTED", "detail.who": "bob"}},
        {"none": {"event": "APP.PERSON.HOURS", "detail.who": "bob"}},
        {"none": {"event": "APP.PERSON.DAYS", "detail.who": "bob"}}
      ]
    },
    {
      "id": "C11",
      "text": "Человек с хотя бы одной верной записью присутствует в people",
      "check": "test",
      "why_check": "для каждого человека из people emit'ятся APP.PERSON.ACCEPTED и APP.PERSON.HOURS",
      "expect": [
        {"match": {"event": "APP.PERSON.ACCEPTED", "detail.who": "anna"}, "min": 1},
        {"match": {"event": "APP.PERSON.HOURS", "detail.who": "anna"}, "min": 1}
      ]
    }
  ]
}
>>>

<<<FILE src/app.py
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
>>>

<<<FILE scenario.json
[
  {"norm": 8, "records": [{"who": "bob", "day": 1, "from": 18, "to": 9}]},
  {"norm": 8, "records": [{"who": "anna", "day": 1, "from": 9, "to": 18}]},
  {"norm": 8, "records": [{"who": "anna", "day": 1, "from": 9, "to": 14}, {"who": "anna", "day": 1, "from": 15, "to": 21}]},
  {"norm": 8, "records": [{"who": "anna", "day": 1, "from": 9, "to": 19}, {"who": "anna", "day": 2, "from": 9, "to": 16}]}
]
>>>

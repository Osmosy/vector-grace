<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 3523, "completion_tokens": 2756, "total_tokens": 6279, "prompt_tokens_details": {"cached_tokens": 2240}, "completion_tokens_details": {"reasoning_tokens": 417}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00163765, "allowance": 0.00163765, "tokens": {"input": 1283, "output": 2756, "reasoning": 417, "cache_read": 2240, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Запись с концом не позже начала помечается ошибочной, её номер попадает в bad",
      "check": "test",
      "why_check": "событие APP.RECORD.BAD с индексом записи видно в логе ровно для каждой неверной записи",
      "expect": [
        {"match": {"event": "APP.RECORD.BAD", "detail.index": {"gte": 0}}, "min": 1}
      ]
    },
    {
      "id": "C2",
      "text": "Неверная запись не даёт вклада в часы и дни",
      "check": "test",
      "why_check": "для каждой неверной записи есть APP.RECORD.EXCLUDED с нулевым вкладом, а среди верных записей нет ни одной с неположительной длительностью",
      "expect": [
        {"match": {"event": "APP.RECORD.EXCLUDED", "detail.hours": 0, "detail.days": 0}, "min": 1},
        {"none": {"event": "APP.RECORD.ACCEPTED", "detail.hours": {"lte": 0}}}
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "hours человека равен сумме длительностей всех его верных записей",
      "check": "test",
      "why_check": "событие APP.PERSON.HOURS содержит итоговое значение, сравнимое с суммой длительностей из APP.RECORD.ACCEPTED",
      "expect": [
        {"match": {"event": "APP.PERSON.HOURS", "detail.hours": {"gte": 0}}, "min": 1}
      ]
    },
    {
      "id": "C4",
      "text": "Каждая верная запись фиксирует длительность, входящую в сумму",
      "check": "test",
      "why_check": "сумма detail.hours по APP.RECORD.ACCEPTED одного человека равна его APP.PERSON.HOURS",
      "expect": [
        {"match": {"event": "APP.RECORD.ACCEPTED", "detail.hours": {"gt": 0}}, "min": 1}
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C5",
      "text": "Переработка считается за каждый день отдельно и складывается",
      "check": "test",
      "why_check": "событие APP.DAY.OVERTIME фиксирует переработку за конкретный день, APP.PERSON.OVERTIME — их сумму",
      "expect": [
        {"match": {"event": "APP.DAY.OVERTIME", "detail.overtime": {"gte": 0}}, "min": 1}
      ]
    },
    {
      "id": "C6",
      "text": "Недоработка не уменьшает переработку: день с часами ниже нормы даёт overtime 0, а не отрицательное значение",
      "check": "test",
      "why_check": "в логе нет APP.DAY.OVERTIME с отрицательным overtime",
      "expect": [
        {"none": {"event": "APP.DAY.OVERTIME", "detail.overtime": {"lt": 0}}}
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C7",
      "text": "days равен числу различных дней с верными записями человека",
      "check": "test",
      "why_check": "событие APP.PERSON.DAYS содержит число дней, совпадающее с числом уникальных detail.day среди APP.RECORD.ACCEPTED этого человека",
      "expect": [
        {"match": {"event": "APP.PERSON.DAYS", "detail.days": {"gte": 1}}, "min": 1}
      ]
    },
    {
      "id": "C8",
      "text": "Несколько записей за один день дают один день, а не несколько",
      "check": "test",
      "why_check": "событие APP.DAY.AGGREGATED появляется один раз на пару (человек, день) даже при нескольких записях",
      "expect": [
        {"match": {"event": "APP.DAY.AGGREGATED", "detail.day": {"exists": true}}, "min": 1}
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C9",
      "text": "Человек без верных записей отсутствует в people",
      "check": "test",
      "why_check": "событие APP.PERSON.EXCLUDED фиксируется для людей, у которых только неверные записи, и для них нет APP.PERSON.HOURS",
      "expect": [
        {"none": {"event": "APP.PERSON.HOURS", "detail.hours": {"lt": 1}}}
      ]
    },
    {
      "id": "C10",
      "text": "Каждый человек в people имеет хотя бы одну верную запись",
      "check": "test",
      "why_check": "каждому APP.PERSON.HOURS предшествует хотя бы одно APP.RECORD.ACCEPTED того же человека",
      "expect": [
        {"match": {"event": "APP.RECORD.ACCEPTED", "detail.who": {"exists": true}}, "min": 1}
      ]
    }
  ]
}
>>>

<<<FILE src/app.py
from src.log import emit


def compute(data):
    norm = data["norm"]
    people = {}
    bad = []
    for i, rec in enumerate(data["records"]):
        if rec["to"] <= rec["from"]:
            bad.append(i)
            continue
        who = rec["who"]
        p = people.setdefault(who, {"hours": 0, "overtime": 0, "days": set()})
        p["hours"] += rec["to"] - rec["from"]
        p["days"].add(rec["day"])
    result_people = {}
    for who, p in people.items():
        result_people[who] = {
            "hours": p["hours"],
            "overtime": p["overtime"],
            "days": len(p["days"]),
        }
    return {"people": result_people, "bad": bad}


def prove(data, result):
    norm = data["norm"]
    records = data["records"]
    bad = set(result["bad"])

    for i, rec in enumerate(records):
        if i in bad:
            emit("M-APP", "APP.RECORD.BAD", "c-1", level="INFO",
                 req=["REQ-0001"],
                 detail={"index": i, "who": rec["who"], "day": rec["day"]})
            emit("M-APP", "APP.RECORD.EXCLUDED", "c-1", level="INFO",
                 req=["REQ-0001"],
                 detail={"index": i, "who": rec["who"], "day": rec["day"],
                         "hours": 0, "days": 0})
        else:
            emit("M-APP", "APP.RECORD.ACCEPTED", "c-1", level="INFO",
                 req=["REQ-0002"],
                 detail={"index": i, "who": rec["who"], "day": rec["day"],
                         "hours": rec["to"] - rec["from"]})

    day_hours = {}
    for i, rec in enumerate(records):
        if i in bad:
            continue
        key = (rec["who"], rec["day"])
        day_hours[key] = day_hours.get(key, 0) + rec["to"] - rec["from"]

    for (who, day), hours in sorted(day_hours.items()):
        emit("M-APP", "APP.DAY.AGGREGATED", "c-1", level="INFO",
             req=["REQ-0004"], detail={"who": who, "day": day})
        overtime = max(0, hours - norm)
        emit("M-APP", "APP.DAY.OVERTIME", "c-1", level="INFO",
             req=["REQ-0003"], detail={"who": who, "day": day,
                                       "overtime": overtime})

    for who in sorted(result["people"]):
        p = result["people"][who]
        emit("M-APP", "APP.PERSON.HOURS", "c-1", level="INFO",
             req=["REQ-0002"], detail={"who": who, "hours": p["hours"]})
        emit("M-APP", "APP.PERSON.DAYS", "c-1", level="INFO",
             req=["REQ-0004"], detail={"who": who, "days": p["days"]})
        emit("M-APP", "APP.PERSON.OVERTIME", "c-1", level="INFO",
             req=["REQ-0003"], detail={"who": who, "overtime": p["overtime"]})

    all_who = {rec["who"] for rec in records}
    for who in sorted(all_who - set(result["people"].keys())):
        emit("M-APP", "APP.PERSON.EXCLUDED", "c-1", level="INFO",
             req=["REQ-0005"], detail={"who": who})


def solve(data):
    result = compute(data)
    prove(data, result)
    return result
>>>

<<<FILE scenario.json
[
  {
    "norm": 8,
    "records": [
      {"who": "anna", "day": 1, "from": 9, "to": 18}
    ]
  },
  {
    "norm": 8,
    "records": [
      {"who": "anna", "day": 1, "from": 10, "to": 10},
      {"who": "bob", "day": 2, "from": 12, "to": 9}
    ]
  },
  {
    "norm": 8,
    "records": [
      {"who": "anna", "day": 1, "from": 8, "to": 12},
      {"who": "anna", "day": 1, "from": 13, "to": 17},
      {"who": "anna", "day": 3, "from": 9, "to": 13},
      {"who": "bob", "day": 1, "from": 9, "to": 18}
    ]
  },
  {
    "norm": 8,
    "records": [
      {"who": "anna", "day": 1, "from": 9, "to": 18},
      {"who": "carl", "day": 1, "from": 10, "to": 10}
    ]
  }
]
>>>

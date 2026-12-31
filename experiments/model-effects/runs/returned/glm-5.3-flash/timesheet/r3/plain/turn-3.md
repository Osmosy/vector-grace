<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 3310, "completion_tokens": 3524, "total_tokens": 6834, "prompt_tokens_details": {"cached_tokens": 1120}, "completion_tokens_details": {"reasoning_tokens": 939}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0021241, "allowance": 0.0021241, "tokens": {"input": 2190, "output": 3524, "reasoning": 939, "cache_read": 1120, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Каждая запись с to <= from попадает в bad и не учитывается в часах и днях",
      "check": "test",
      "why_check": "Лог фиксирует APP.REC.BAD для каждого ошибочного индекса; у bob все записи ошибочны, и отсутствие APP.REC.OK для bob доказывает, что ошибочные записи исключены из расчётов",
      "expect": [
        {"match": {"event": "APP.REC.BAD", "detail.who": "bob"}, "min": 1},
        {"none": {"event": "APP.REC.OK", "detail.who": "bob"}},
        {"none": {"event": "APP.BAD", "detail.x": 1}}
      ]
    },
    {
      "id": "C2",
      "text": "Номера в bad считаются с нуля и идут по возрастанию",
      "check": "test",
      "why_check": "APP.REC.BAD содержит detail.idx; проверка нижней границы idx >= 0 видна в логе",
      "expect": [
        {"match": {"event": "APP.REC.BAD", "detail.idx": 0}, "min": 1},
        {"none": {"event": "APP.REC.BAD", "detail.idx": {"lt": 0}}}
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "hours равен сумме длительностей всех верных записей человека",
      "check": "test",
      "why_check": "Для каждой верной записи логируется APP.REC.OK с detail.hours; итог APP.PEOPLE.FINAL должен равняться сумме этих часов (у carl: 8+2+1=11)",
      "expect": [
        {"match": {"event": "APP.REC.OK", "detail.who": "anna", "detail.hours": 9}, "min": 1},
        {"match": {"event": "APP.REC.OK", "detail.who": "carl", "detail.hours": 8}, "min": 1},
        {"match": {"event": "APP.REC.OK", "detail.who": "carl", "detail.hours": 2}, "min": 1},
        {"match": {"event": "APP.REC.OK", "detail.who": "carl", "detail.hours": 1}, "min": 1},
        {"match": {"event": "APP.PEOPLE.FINAL", "detail.who": "carl", "detail.hours": 11}, "min": 1},
        {"none": {"event": "APP.REC.OK", "detail.hours": {"lt": 0}}}
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C4",
      "text": "overtime считается по каждому дню как превышение дневной суммы над norm, недоработка другого дня её не уменьшает",
      "check": "test",
      "why_check": "APP.DAY.SUM логирует detail.overtime по каждому дню (только неотрицательное); у carl день с total=8 при norm=7 даёт overtime=1, а дни с total=2 и total=1 дают overtime=0 и не гасят переработку",
      "expect": [
        {"match": {"event": "APP.DAY.SUM", "detail.who": "carl", "detail.day": 3, "detail.total": 8, "detail.overtime": 1}, "min": 1},
        {"match": {"event": "APP.DAY.SUM", "detail.who": "carl", "detail.day": 4, "detail.total": 2, "detail.overtime": 0}, "min": 1},
        {"match": {"event": "APP.DAY.SUM", "detail.who": "carl", "detail.day": 5, "detail.total": 1, "detail.overtime": 0}, "min": 1},
        {"match": {"event": "APP.PEOPLE.FINAL", "detail.who": "carl", "detail.overtime": 1}, "min": 1},
        {"none": {"event": "APP.DAY.SUM", "detail.overtime": {"lt": 0}}}
      ]
    },
    {
      "id": "C5",
      "text": "Несколько записей за один день складываются до сравнения с norm",
      "check": "test",
      "why_check": "APP.DAY.SUM содержит detail.total — сумму по дню; для anna день 1 во втором входе даёт total=10 из записей 9 и 1, что видно как единственное событие с суммарным total",
      "expect": [
        {"match": {"event": "APP.DAY.SUM", "detail.who": "anna", "detail.day": 1, "detail.total": 10}, "min": 1},
        {"match": {"event": "APP.PEOPLE.FINAL", "detail.who": "anna", "detail.overtime": 2}, "min": 1},
        {"none": {"event": "APP.DAY.SUM", "detail.total": {"lt": 0}}}
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C6",
      "text": "days равен числу разных дней с верными записями человека",
      "check": "test",
      "why_check": "APP.DAY.SUM логируется ровно один раз на пару (человек, день); у carl три разных дня — detail.days в APP.PEOPLE.FINAL равно 3",
      "expect": [
        {"match": {"event": "APP.DAY.SUM", "detail.who": "carl", "detail.day": 3}, "min": 1},
        {"match": {"event": "APP.DAY.SUM", "detail.who": "carl", "detail.day": 4}, "min": 1},
        {"match": {"event": "APP.DAY.SUM", "detail.who": "carl", "detail.day": 5}, "min": 1},
        {"match": {"event": "APP.PEOPLE.FINAL", "detail.who": "carl", "detail.days": 3}, "min": 1},
        {"match": {"event": "APP.PEOPLE.FINAL", "detail.who": "anna", "detail.days": 1}, "min": 1}
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C7",
      "text": "Человек без единой верной записи отсутствует в people",
      "check": "test",
      "why_check": "APP.PEOPLE.FINAL логируется только при наличии верных записей; у bob все записи ошибочны, поэтому APP.PEOPLE.FINAL для bob не должно существовать",
      "expect": [
        {"match": {"event": "APP.REC.BAD", "detail.who": "bob"}, "min": 1},
        {"none": {"event": "APP.PEOPLE.FINAL", "detail.who": "bob"}},
        {"none": {"event": "APP.PEOPLE.FINAL", "detail.days": 0}},
        {"none": {"event": "APP.PEOPLE.FINAL", "detail.hours": 0}}
      ]
    }
  ]
}
>>>

<<<FILE src/app.py
def solve(data: dict) -> dict:
    from src.log import emit

    norm = data.get("norm", 0)
    records = data.get("records", [])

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

    overtime_by_person = {}
    days_by_person = {}
    hours_by_person = {}
    for (who, day) in sorted(day_totals.keys(), key=lambda k: (str(k[0]), k[1])):
        total = day_totals[(who, day)]
        overtime = max(0, total - norm)
        emit("M-APP", "APP.DAY.SUM", "c-1", level="INFO",
             req=["REQ-0003", "REQ-0004"],
             detail={"who": who, "day": day, "total": total, "overtime": overtime})
        overtime_by_person[who] = overtime_by_person.get(who, 0) + overtime
        days_by_person[who] = days_by_person.get(who, 0) + 1
        hours_by_person[who] = hours_by_person.get(who, 0) + total

    result_people = {}
    for who in sorted(hours_by_person, key=str):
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

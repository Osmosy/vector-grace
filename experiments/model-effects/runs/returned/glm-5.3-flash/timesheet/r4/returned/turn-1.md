<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 689, "completion_tokens": 1530, "total_tokens": 2219, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 43}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00086835, "allowance": 0.00086835, "tokens": {"input": 689, "output": 1530, "reasoning": 43, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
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
      "why_check": "после отбраковки видны только суммы по верным записям; в кейсе из одной плохой записи часов и дней быть не должно",
      "expect": [
        {"match": {"event": "APP.REC.BAD", "detail.index": 0}, "min": 1},
        {"none": {"event": "APP.PERSON.HOURS", "detail.who": "anna"}},
        {"none": {"event": "APP.PERSON.DAYS", "detail.who": "anna"}}
      ]
    },
    {
      "id": "C3",
      "text": "Верная запись не попадает в bad",
      "check": "test",
      "why_check": "для записи from<to событие APP.REC.BAD отсутствует, значит bad пуст",
      "expect": [
        {"none": {"event": "APP.REC.BAD", "detail.index": 0}}
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C4",
      "text": "hours равен сумме длительностей всех верных записей человека",
      "check": "test",
      "why_check": "событие APP.PERSON.HOURS фиксирует итоговую сумму; в кейсе 9-18 это 9",
      "expect": [
        {"match": {"event": "APP.PERSON.HOURS", "detail.who": "anna", "detail.hours": 9}, "min": 1}
      ]
    },
    {
      "id": "C5",
      "text": "Несколько верных записей одного человека складываются",
      "check": "test",
      "why_check": "две записи дают сумму длительностей, а не последнюю или первую",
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
      "why_check": "событие APP.DAY.OVERTIME содержит день, дневную сумму и переработку; видно, что расчёт дневной",
      "expect": [
        {"match": {"event": "APP.DAY.OVERTIME", "detail.who": "anna", "detail.day": 1, "detail.day_hours": 9, "detail.overtime": 1}, "min": 1}
      ]
    },
    {
      "id": "C7",
      "text": "Недоработка в один день не уменьшает переработку другого дня",
      "check": "test",
      "why_check": "в дне с суммой меньше norm событие APP.DAY.OVERTIME с overtime=0 не влияет на итог; итоговый overtime равен сумме только положительных дневных переработок",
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
      "why_check": "событие APP.PERSON.DAYS фиксирует количество уникальных дней; несколько записей за один день дают days=1",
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
      "why_check": "нет ни APP.PERSON.HOURS, ни APP.PERSON.DAYS для такого человека — он не попадает в итог",
      "expect": [
        {"match": {"event": "APP.REC.BAD", "detail.who": "anna"}, "min": 1},
        {"none": {"event": "APP.PERSON.HOURS", "detail.who": "anna"}},
        {"none": {"event": "APP.PERSON.DAYS", "detail.who": "anna"}}
      ]
    },
    {
      "id": "C11",
      "text": "Человек с хотя бы одной верной записью присутствует",
      "check": "test",
      "why_check": "событие APP.PERSON.ACCEPTED для верной записи гарантирует появление человека в people",
      "expect": [
        {"match": {"event": "APP.PERSON.ACCEPTED", "detail.who": "anna"}, "min": 1},
        {"match": {"event": "APP.PERSON.HOURS", "detail.who": "anna"}, "min": 1}
      ]
    }
  ]
}
>>>


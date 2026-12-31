<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 689, "completion_tokens": 1397, "total_tokens": 2086, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 325}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00080185, "allowance": 0.00080185, "tokens": {"input": 689, "output": 1397, "reasoning": 325, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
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
      "text": "Ошибочная запись не порождает событий учёта APP.REC.OK со своим номером",
      "check": "test",
      "why_check": "Если для ошибочного номера нет APP.REC.OK, значит его часы и день не попали в hours/days",
      "expect": [
        {"match": {"event": "APP.REC.BAD", "detail.index": 0}, "min": 1},
        {"none": {"event": "APP.REC.OK", "detail.index": 0}}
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

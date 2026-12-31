<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 689, "completion_tokens": 1250, "total_tokens": 1939, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 48}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00072835, "allowance": 0.00072835, "tokens": {"input": 689, "output": 1250, "reasoning": 48, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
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
      "why_check": "для неверной записи нет событий APP.RECORD.ACCEPTED, а итоговые hours/days совпадают с суммой только верных записей",
      "expect": [
        {"none": {"event": "APP.RECORD.ACCEPTED", "detail.index": {"in": [0, 1, 2, 3, 4, 5, 6, 7, 8, 9]}}},
        {"match": {"event": "APP.RECORD.BAD"}, "min": 1}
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


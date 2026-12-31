<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 689, "completion_tokens": 1004, "total_tokens": 1693, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 65}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00060535, "allowance": 0.00060535, "tokens": {"input": 689, "output": 1004, "reasoning": 65, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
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
      "text": "Ошибочная запись не даёт события успешного учёта часов",
      "check": "test",
      "why_check": "Если бы ошибочная запись учитывалась, появилось бы APP.REC.OK с её индексом; таких событий нет",
      "expect": [
        {"none": {"event": "APP.REC.OK", "detail.index": {"in": [0]}}}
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
        {"match": {"event": "APP.PERSON.SKIPPED", "detail.reason": "no_valid_records"}, "min": 0}
      ]
    }
  ]
}
>>>


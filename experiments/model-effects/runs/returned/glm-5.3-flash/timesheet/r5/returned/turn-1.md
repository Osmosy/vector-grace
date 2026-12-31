<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 689, "completion_tokens": 987, "total_tokens": 1676, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 44}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00059685, "allowance": 0.00059685, "tokens": {"input": 689, "output": 987, "reasoning": 44, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
```json
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Каждая запись с концом не позже начала помечается как ошибочная с корректным номером",
      "check": "test",
      "why_check": "Лог фиксирует событие APP.BAD.RECORD с индексом записи; наличие события для невалидной записи доказывает её попадание в bad",
      "expect": [
        {"match": {"event": "APP.BAD.RECORD", "detail.index": 0}, "min": 1}
      ]
    },
    {
      "id": "C2",
      "text": "Ошибочная запись не даёт вклада в часы и дни",
      "check": "test",
      "why_check": "Вклад в часы логируется отдельным событием APP.HOURS.ADD; отсутствие события с индексом ошибочной записи доказывает, что она не учтена",
      "expect": [
        {"none": {"event": "APP.HOURS.ADD", "detail.index": 0}}
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "hours равен сумме длительностей всех верных записей человека",
      "check": "test",
      "why_check": "Итог по человеку логируется событием APP.PERSON.RESULT с полем hours; для верных записей длительности логируются в APP.HOURS.ADD, что позволяет сверить сумму",
      "expect": [
        {"match": {"event": "APP.PERSON.RESULT", "detail.who": "anna", "detail.hours": 9}, "min": 1},
        {"match": {"event": "APP.HOURS.ADD", "detail.who": "anna", "detail.hours": 9}, "min": 1}
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C4",
      "text": "overtime считается за каждый день отдельно как превышение нормы, без компенсации недоработкой другого дня",
      "check": "test",
      "why_check": "Событие APP.OVERTIME.DAY логирует переработку за конкретный день; итоговое APP.PERSON.RESULT содержит сумму дневных переработок",
      "expect": [
        {"match": {"event": "APP.OVERTIME.DAY", "detail.who": "anna", "detail.day": 1, "detail.overtime": 1}, "min": 1},
        {"match": {"event": "APP.PERSON.RESULT", "detail.who": "anna", "detail.overtime": 1}, "min": 1},
        {"none": {"event": "APP.OVERTIME.DAY", "detail.overtime": {"lt": 0}}}
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C5",
      "text": "days равен числу разных дней с верными записями человека",
      "check": "test",
      "why_check": "Каждый уникальный день логируется событием APP.DAY.COUNTED; итог APP.PERSON.RESULT содержит поле days",
      "expect": [
        {"match": {"event": "APP.DAY.COUNTED", "detail.who": "anna", "detail.day": 1}, "min": 1},
        {"match": {"event": "APP.PERSON.RESULT", "detail.who": "anna", "detail.days": 1}, "min": 1}
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C6",
      "text": "Человек без единой верной записи отсутствует в people",
      "check": "test",
      "why_check": "APP.PERSON.RESULT логируется только для людей, у которых была хотя бы одна верная запись; отсутствие такого события для человека без верных записей доказывает его исключение",
      "expect": [
        {"match": {"event": "APP.PERSON.RESULT", "detail.who": "anna", "detail.hours": {"gte": 0}}, "min": 1},
        {"none": {"event": "APP.PERSON.RESULT", "detail.hours": {"exists": false}}}
      ]
    }
  ]
}
>>>
```

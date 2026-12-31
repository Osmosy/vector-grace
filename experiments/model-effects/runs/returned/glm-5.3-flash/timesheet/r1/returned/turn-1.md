<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 689, "completion_tokens": 872, "total_tokens": 1561, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 40}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00053935, "allowance": 0.00053935, "tokens": {"input": 689, "output": 872, "reasoning": 40, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
```json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Запись с концом не позже начала помечается как ошибочная и попадает в bad",
      "check": "test",
      "why_check": "событие отклонения записи содержит её номер, виден в логе",
      "expect": [
        {"match": {"event": "APP.RECORD.REJECTED", "detail.reason": "end_not_after_start"}, "min": 1}
      ]
    },
    {
      "id": "C2",
      "text": "Верный записи не отклоняются по этой причине",
      "check": "test",
      "why_check": "отсутствие отклонений у записей, где to > from",
      "expect": [
        {"none": {"event": "APP.RECORD.REJECTED", "detail.to": {"lte": "detail.from"}}}
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "hours человека равен сумме длительностей его верных записей",
      "check": "test",
      "why_check": "событие итога по человеку содержит hours и исходные длительности",
      "expect": [
        {"match": {"event": "APP.PERSON.TOTAL", "detail.hours": {"gte": 0}}, "min": 1}
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C4",
      "text": "overtime считается за каждый день отдельно как сумма записей дня минус norm, отрицательные значения не уменьшают переработку",
      "check": "test",
      "why_check": "событие переработки за день содержит дневную сумму и вклад в overtime",
      "expect": [
        {"match": {"event": "APP.OVERTIME.DAY"}, "min": 1},
        {"none": {"event": "APP.OVERTIME.DAY", "detail.day_overtime": {"lt": 0}}}
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C5",
      "text": "days равен числу различных дней с верными записями человека",
      "check": "test",
      "why_check": "событие уникального дня фиксируется один раз на пару человек-день",
      "expect": [
        {"match": {"event": "APP.DAY.SEEN"}, "min": 1},
        {"none": {"event": "APP.DAY.SEEN", "detail.duplicate": true}}
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C6",
      "text": "Человек без верных записей отсутствует в people",
      "check": "test",
      "why_check": "событие включения в people возникает только при наличии хотя бы одной верной записи",
      "expect": [
        {"match": {"event": "APP.PERSON.TOTAL", "detail.days": {"gte": 1}}, "min": 1},
        {"none": {"event": "APP.PERSON.TOTAL", "detail.days": {"lt": 1}}}
      ]
    },
    {
      "id": "C7",
      "text": "Полностью отклонённый человек не получает итогового события",
      "check": "test",
      "why_check": "событие пропуска человека видно, итогового события для него нет",
      "expect": [
        {"match": {"event": "APP.PERSON.SKIPPED"}, "min": 1},
        {"none": {"event": "APP.PERSON.TOTAL", "detail.who": {"eq": "APP.PERSON.SKIPPED.who"}}}
      ]
    }
  ]
}
```


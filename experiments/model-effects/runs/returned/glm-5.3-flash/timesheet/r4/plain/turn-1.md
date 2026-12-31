<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 689, "completion_tokens": 1690, "total_tokens": 2379, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 548}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00094835, "allowance": 0.00094835, "tokens": {"input": 689, "output": 1690, "reasoning": 548, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
```json
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Запись с концом не позже начала помечается ошибочной: в логе есть событие APP.REC_BAD с её номером",
      "check": "test",
      "why_check": "номер ошибочной записи фиксируется в момент отбраковки и виден в логе",
      "expect": [
        {"match": {"event": "APP.REC_BAD", "detail.index": 0}, "min": 1}
      ]
    },
    {
      "id": "C2",
      "text": "Ошибочная запись не попадает в подсчёт: нет события APP.REC_ACCEPTED с её номером",
      "check": "test",
      "why_check": "учёт часов и дней идёт только через APP.REC_ACCEPTED, отсутствие события для номера 0 доказывает, что запись не учтена",
      "expect": [
        {"none": {"event": "APP.REC_ACCEPTED", "detail.index": 0}}
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "hours равен сумме часов по верным записям (9 = 18 - 9)",
      "check": "test",
      "why_check": "итоговые часы человека пишутся в APP.PERSON и сравнимы с суммой входных записей",
      "expect": [
        {"match": {"event": "APP.PERSON", "detail.who": "anna", "detail.hours": 9}, "min": 1}
      ]
    },
    {
      "id": "C4",
      "text": "hours не превышает сумму верных записей",
      "check": "test",
      "why_check": "если бы ошибочная или лишняя запись попала в сумму, hours был бы больше 9",
      "expect": [
        {"none": {"event": "APP.PERSON", "detail.who": "anna", "detail.hours": {"gt": 9}}}
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C5",
      "text": "overtime за день 1 равен 1 (9 часов минус норма 8)",
      "check": "test",
      "why_check": "переработка за каждый день фиксируется отдельным событием APP.OVERTIME",
      "expect": [
        {"match": {"event": "APP.OVERTIME", "detail.who": "anna", "detail.day": 1, "detail.overtime": 1}, "min": 1}
      ]
    },
    {
      "id": "C6",
      "text": "для дня 1 нет иного значения overtime (записи за день складываются до единственного итога)",
      "check": "test",
      "why_check": "любое значение кроме 1 означало бы двойной счёт или игнорирование части записей",
      "expect": [
        {"none": {"event": "APP.OVERTIME", "detail.who": "anna", "detail.day": 1, "detail.overtime": {"ne": 1}}}
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C7",
      "text": "days равен числу разных дней с верными записями (1)",
      "check": "test",
      "why_check": "число отработанных дней пишется в APP.PERSON",
      "expect": [
        {"match": {"event": "APP.PERSON", "detail.who": "anna", "detail.days": 1}, "min": 1}
      ]
    },
    {
      "id": "C8",
      "text": "нет иного значения days у человека",
      "check": "test",
      "why_check": "дублирование дня или лишний день дали бы значение, отличное от 1",
      "expect": [
        {"none": {"event": "APP.PERSON", "detail.who": "anna", "detail.days": {"ne": 1}}}
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C9",
      "text": "человек с верными записями присутствует в people",
      "check": "test",
      "why_check": "наличие APP.PERSON для anna доказывает включение в people",
      "expect": [
        {"match": {"event": "APP.PERSON", "detail.who": "anna"}, "min": 1}
      ]
    },
    {
      "id": "C10",
      "text": "человек без верных записей не создаёт записи в people",
      "check": "test",
      "why_check": "APP.PERSON создаётся только при наличии хотя бы одной верной записи: нулевые hours или days в логе невозможны",
      "expect": [
        {"none": {"event": "APP.PERSON", "detail.hours": 0}},
        {"none": {"event": "APP.PERSON", "detail.days": 0}}
      ]
    }
  ]
}
>>>
```

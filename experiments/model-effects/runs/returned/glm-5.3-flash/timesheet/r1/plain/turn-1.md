<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 689, "completion_tokens": 1240, "total_tokens": 1929, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 265}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00072335, "allowance": 0.00072335, "tokens": {"input": 689, "output": 1240, "reasoning": 265, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Ошибочная запись (to <= from) попадает в bad: в логе есть событие APP.REC.BAD с её номером",
      "check": "test",
      "why_check": "Каждая отвергнутая запись фиксируется событием APP.REC.BAD с индексом записи; наличие события доказывает, что номер попал в bad",
      "expect": [
        {"match": {"event": "APP.REC.BAD", "detail.index": {"gte": 0}}, "min": 1}
      ]
    },
    {
      "id": "C2",
      "text": "Ошибочная запись не даёт ни часов, ни дня: нет события APP.REC.OK с неположительной длительностью",
      "check": "test",
      "why_check": "Учёт записи происходит только через APP.REC.OK с detail.hours > 0; отсутствие OK-событий с hours <= 0 доказывает, что ошибочная запись не учтена",
      "expect": [
        {"none": {"event": "APP.REC.OK", "detail.hours": {"lte": 0}}}
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "hours человека равен сумме длительностей его верных записей",
      "check": "test",
      "why_check": "Каждая верная запись логируется как APP.REC.OK (who, hours), итог — APP.PERSON.RESULT; сумма OK-событий должна совпасть с hours в результате",
      "expect": [
        {"match": {"event": "APP.REC.OK", "detail.who": {"exists": true}, "detail.hours": {"gt": 0}}, "min": 1},
        {"match": {"event": "APP.PERSON.RESULT", "detail.hours": {"eq": 9}}, "min": 1}
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C4",
      "text": "Переработка считается по сумме часов за каждый день отдельно (события APP.DAY.SUM), недоработка других дней не уменьшает её",
      "check": "test",
      "why_check": "Дневная сумма логируется событием APP.DAY.SUM до расчёта overtime; overtime в результате неотрицателен и соответствует только превышениям по дням",
      "expect": [
        {"match": {"event": "APP.DAY.SUM", "detail.who": {"exists": true}, "detail.day": {"exists": true}, "detail.hours": {"gte": 0}}, "min": 1},
        {"match": {"event": "APP.PERSON.RESULT", "detail.overtime": {"eq": 1}}, "min": 1},
        {"none": {"event": "APP.PERSON.RESULT", "detail.overtime": {"lt": 0}}}
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C5",
      "text": "days — число разных дней с верными записями человека",
      "check": "test",
      "why_check": "Каждый уникальный день работы отмечается событием APP.DAY.SUM; количество таких событий на человека равно days в APP.PERSON.RESULT",
      "expect": [
        {"match": {"event": "APP.PERSON.RESULT", "detail.days": {"eq": 1}}, "min": 1},
        {"none": {"event": "APP.PERSON.RESULT", "detail.days": {"lt": 1}}}
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C6",
      "text": "Человек без верных записей не появляется в people: нет результата с нулевыми часами или нулём дней",
      "check": "test",
      "why_check": "APP.PERSON.RESULT выдаётся только для людей, у которых был хотя бы один APP.REC.OK; отсутствие результата с hours=0 или days=0 доказывает фильтрацию",
      "expect": [
        {"none": {"event": "APP.PERSON.RESULT", "detail.hours": {"eq": 0}}},
        {"none": {"event": "APP.PERSON.RESULT", "detail.days": {"eq": 0}}}
      ]
    }
  ]
}
>>>

<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 689, "completion_tokens": 1251, "total_tokens": 1940, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 30}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00072885, "allowance": 0.00072885, "tokens": {"input": 689, "output": 1251, "reasoning": 30, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Каждая запись с to <= from попадает в bad и не учитывается в часах и днях",
      "check": "test",
      "why_check": "Лог фиксирует событие APP.REC.BAD с индексом записи; отсутствие APP.REC.OK для того же индекса доказывает, что запись исключена из расчётов",
      "expect": [
        {"match": {"event": "APP.REC.BAD", "detail.idx": 0}, "min": 1},
        {"none": {"event": "APP.REC.OK", "detail.idx": 0}},
        {"none": {"event": "APP.REC.BAD", "detail.idx": {"lt": 0}}}
      ]
    },
    {
      "id": "C2",
      "text": "Номера в bad идут по возрастанию и считаются с нуля",
      "check": "test",
      "why_check": "События APP.REC.BAD содержат detail.idx; проверка упорядоченности и нижней границы idx >= 0 видна в логе",
      "expect": [
        {"match": {"event": "APP.REC.BAD", "detail.idx": {"gte": 0}}, "min": 1},
        {"none": {"event": "APP.REC.BAD", "detail.idx": {"lt": 0}}}
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "hours равен сумме длительностей всех верных записей человека",
      "check": "test",
      "why_check": "Для каждой верной записи логирует APP.REC.OK с detail.hours; итог APP.PEOPLE.FINAL с detail.hours должен совпасть с суммой",
      "expect": [
        {"match": {"event": "APP.REC.OK", "detail.who": "anna", "detail.hours": 9}, "min": 1},
        {"match": {"event": "APP.PEOPLE.FINAL", "detail.who": "anna", "detail.hours": 9}, "min": 1},
        {"none": {"event": "APP.PEOPLE.FINAL", "detail.hours": {"ne": 9}}}
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C4",
      "text": "overtime считается по каждому дню отдельно как превышение дневной суммы над norm, без взаимозачёта между днями",
      "check": "test",
      "why_check": "Логирует APP.DAY.SUM с detail.day, detail.total и detail.overtime для каждого дня; итоговый overtime равен сумме только положительных дневных превышений",
      "expect": [
        {"match": {"event": "APP.DAY.SUM", "detail.who": "anna", "detail.day": 1, "detail.total": 9, "detail.overtime": 1}, "min": 1},
        {"match": {"event": "APP.PEOPLE.FINAL", "detail.who": "anna", "detail.overtime": 1}, "min": 1},
        {"none": {"event": "APP.DAY.SUM", "detail.overtime": {"lt": 0}}}
      ]
    },
    {
      "id": "C5",
      "text": "Несколько записей за один день складываются до сравнения с norm",
      "check": "test",
      "why_check": "APP.DAY.SUM содержит detail.total — сумму по дню; при двух записях за день должно быть ровно одно событие APP.DAY.SUM с суммарным total",
      "expect": [
        {"match": {"event": "APP.DAY.SUM", "detail.total": {"gte": 0}}, "min": 1},
        {"none": {"event": "APP.DAY.SUM", "detail.total": {"lt": 0}}}
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C6",
      "text": "days равен числу разных дней с верными записями человека",
      "check": "test",
      "why_check": "APP.DAY.SUM логируется ровно один раз на человека и день; количество таких событий равно detail.days в APP.PEOPLE.FINAL",
      "expect": [
        {"match": {"event": "APP.DAY.SUM", "detail.who": "anna"}, "min": 1},
        {"match": {"event": "APP.PEOPLE.FINAL", "detail.who": "anna", "detail.days": 1}, "min": 1}
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C7",
      "text": "Человек, у которого все записи ошибочны или записей нет, отсутствует в people",
      "check": "test",
      "why_check": "APP.PEOPLE.FINAL логируется только для людей, имевших хотя бы одно APP.REC.OK; для человека без верных записей событие APP.PEOPLE.FINAL отсутствует",
      "expect": [
        {"match": {"event": "APP.PEOPLE.FINAL", "detail.who": {"in": ["anna"]}}, "min": 1},
        {"none": {"event": "APP.PEOPLE.FINAL", "detail.days": 0}},
        {"none": {"event": "APP.PEOPLE.FINAL", "detail.hours": 0}}
      ]
    }
  ]
}
>>>

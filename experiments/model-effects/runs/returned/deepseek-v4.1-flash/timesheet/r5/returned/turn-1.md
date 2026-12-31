<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 759, "completion_tokens": 7733, "total_tokens": 8492, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 0, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 4920, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00475365, "allowance": 0.00285219, "tokens": {"input": 759, "output": 7733, "reasoning": 4920, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Запись с концом раньше начала отклоняется, попадает в bad и не увеличивает часы и число дней.",
      "check": "test",
      "why_check": "В тестовом случае reject_before есть верная запись на 3 часа в день 1 и ошибочная запись во второй день; лог должен показать отклонение индекса 1, наличие его в bad и итог только 3 часа и 1 день.",
      "expect": [
        {
          "match": {
            "event": "APP.RECORD.REJECTED",
            "detail.case": "reject_before",
            "detail.index": 1,
            "detail.reason": "end_not_after_start"
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.OUTPUT.BAD",
            "detail.case": "reject_before",
            "detail.index": 1
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.RECORD.ACCEPTED",
            "detail.case": "reject_before",
            "detail.index": 1
          }
        },
        {
          "match": {
            "event": "APP.PERSON.SUMMARY",
            "detail.case": "reject_before",
            "detail.who": "anna",
            "detail.hours": 3,
            "detail.days": 1
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PERSON.SUMMARY",
            "detail.case": "reject_before",
            "detail.who": "anna",
            "detail.hours": {"ne": 3}
          }
        },
        {
          "none": {
            "event": "APP.PERSON.SUMMARY",
            "detail.case": "reject_before",
            "detail.who": "anna",
            "detail.days": {"ne": 1}
          }
        }
      ]
    },
    {
      "id": "C2",
      "text": "Запись с концом, равным началу, также отклоняется и не учитывается в часах и днях.",
      "check": "test",
      "why_check": "В тестовом случае reject_equal к верной записи на 1 час добавлена нулевая запись в другой день; лог должен подтвердить отклонение, наличие в bad и итог 1 час и 1 день.",
      "expect": [
        {
          "match": {
            "event": "APP.RECORD.REJECTED",
            "detail.case": "reject_equal",
            "detail.index": 1,
            "detail.reason": "end_not_after_start"
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.OUTPUT.BAD",
            "detail.case": "reject_equal",
            "detail.index": 1
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.RECORD.ACCEPTED",
            "detail.case": "reject_equal",
            "detail.index": 1
          }
        },
        {
          "match": {
            "event": "APP.PERSON.SUMMARY",
            "detail.case": "reject_equal",
            "detail.who": "anna",
            "detail.hours": 1,
            "detail.days": 1
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PERSON.SUMMARY",
            "detail.case": "reject_equal",
            "detail.who": "anna",
            "detail.hours": {"ne": 1}
          }
        },
        {
          "none": {
            "event": "APP.PERSON.SUMMARY",
            "detail.case": "reject_equal",
            "detail.who": "anna",
            "detail.days": {"ne": 1}
          }
        }
      ]
    },
    {
      "id": "C3",
      "text": "Номера ошибочных записей в bad расположены по возрастанию.",
      "check": "test",
      "why_check": "В тестовом случае bad_order ошибочными являются индексы 0 и 2; позиции в списке bad должны соответствовать 0 и 2 соответственно.",
      "expect": [
        {
          "match": {
            "event": "APP.OUTPUT.BAD",
            "detail.case": "bad_order",
            "detail.position": 0,
            "detail.index": 0
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.OUTPUT.BAD",
            "detail.case": "bad_order",
            "detail.position": 1,
            "detail.index": 2
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.OUTPUT.BAD",
            "detail.case": "bad_order",
            "detail.position": 0,
            "detail.index": {"ne": 0}
          }
        },
        {
          "none": {
            "event": "APP.OUTPUT.BAD",
            "detail.case": "bad_order",
            "detail.position": 1,
            "detail.index": {"ne": 2}
          }
        },
        {
          "none": {
            "event": "APP.OUTPUT.BAD",
            "detail.case": "bad_order",
            "detail.position": {"gte": 2}
          }
        }
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C4",
      "text": "hours человека равен сумме часов всех его верных записей.",
      "check": "test",
      "why_check": "В тестовом случае hours_sum у anna четыре верные записи с суммой 2+3+3+2=10 часов; в логе должна быть единственно возможная итоговая запись с hours=10.",
      "expect": [
        {
          "match": {
            "event": "APP.PERSON.SUMMARY",
            "detail.case": "hours_sum",
            "detail.who": "anna",
            "detail.hours": 10
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PERSON.SUMMARY",
            "detail.case": "hours_sum",
            "detail.who": "anna",
            "detail.hours": {"ne": 10}
          }
        }
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C5",
      "text": "Переработка считается по сумме записей внутри дня и по дням складывается; недоработка другого дня её не уменьшает.",
      "check": "test",
      "why_check": "В тестовом случае overtime_rules при норме 8 часы anna по дням равны 10, 6 и 9. День 1 должен дать переработку 2 как сумма двух записей по 5 часов, день 2 — 0, день 3 — 1, а итоговая переработка — 3 без вычитания недоработки дня 2.",
      "expect": [
        {
          "match": {
            "event": "APP.DAY.SUMMARY",
            "detail.case": "overtime_rules",
            "detail.who": "anna",
            "detail.day": 1,
            "detail.total_hours": 10,
            "detail.overtime": 2
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.DAY.SUMMARY",
            "detail.case": "overtime_rules",
            "detail.who": "anna",
            "detail.day": 2,
            "detail.total_hours": 6,
            "detail.overtime": 0
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.DAY.SUMMARY",
            "detail.case": "overtime_rules",
            "detail.who": "anna",
            "detail.day": 3,
            "detail.total_hours": 9,
            "detail.overtime": 1
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.PERSON.SUMMARY",
            "detail.case": "overtime_rules",
            "detail.who": "anna",
            "detail.overtime": 3
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PERSON.SUMMARY",
            "detail.case": "overtime_rules",
            "detail.who": "anna",
            "detail.overtime": {"ne": 3}
          }
        }
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C6",
      "text": "days равен числу разных дней, в которые у человека есть верные записи; несколько записей одного дня считаются один раз.",
      "check": "test",
      "why_check": "В тестовом случае distinct_days у anna две записи в день 1 и одна в день 2; итог должен содержать days=2, а не 3.",
      "expect": [
        {
          "match": {
            "event": "APP.PERSON.SUMMARY",
            "detail.case": "distinct_days",
            "detail.who": "anna",
            "detail.days": 2
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PERSON.SUMMARY",
            "detail.case": "distinct_days",
            "detail.who": "anna",
            "detail.days": {"ne": 2}
          }
        }
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C7",
      "text": "Человек только с ошибочными записями и человек без записей отсутствуют в people.",
      "check": "test",
      "why_check": "В тестовом случае absent_people верная запись есть только у anna, у bob запись ошибочна, у carol записей нет. Лог должен показать people_count=1, наличие только anna и отсутствие записей для bob и carol.",
      "expect": [
        {
          "match": {
            "event": "APP.RESULT",
            "detail.case": "absent_people",
            "detail.people_count": 1
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.PERSON.SUMMARY",
            "detail.case": "absent_people",
            "detail.who": "anna"
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PERSON.SUMMARY",
            "detail.case": "absent_people",
            "detail.who": "bob"
          }
        },
        {
          "none": {
            "event": "APP.PERSON.SUMMARY",
            "detail.case": "absent_people",
            "detail.who": "carol"
          }
        },
        {
          "none": {
            "event": "APP.PERSON.SUMMARY",
            "detail.case": "absent_people",
            "detail.who": {"ne": "anna"}
          }
        }
      ]
    },
    {
      "id": "C8",
      "text": "Если у всех записей ошибочны, people пуст.",
      "check": "test",
      "why_check": "В тестовом случае only_invalid имеется только ошибочная запись; лог должен показать people_count=0 и отсутствие любых итоговых записей людей.",
      "expect": [
        {
          "match": {
            "event": "APP.RESULT",
            "detail.case": "only_invalid",
            "detail.people_count": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PERSON.SUMMARY",
            "detail.case": "only_invalid"
          }
        }
      ]
    }
  ]
}
>>>

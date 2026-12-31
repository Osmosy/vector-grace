<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 759, "completion_tokens": 8780, "total_tokens": 9539, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 5727}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0107637, "allowance": 0.00645822, "tokens": {"input": 759, "output": 8780, "reasoning": 5727, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1.1",
      "text": "Запись с концом не позже начала классифицируется как ошибочная, а классификация не противоречит этому условию.",
      "check": "test",
      "why_check": "В логе видно результат проверки каждой записи, поэтому можно убедиться, что все записи с end <= start помечены неверными и ни одна такая запись не помечена верной.",
      "expect": [
        {
          "match": {
            "event": "APP.RECORD_VALIDATED",
            "detail.end_le_start": true,
            "detail.valid": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.RECORD_VALIDATED",
            "detail.end_le_start": true,
            "detail.valid": true
          }
        },
        {
          "none": {
            "event": "APP.RECORD_VALIDATED",
            "detail.end_le_start": false,
            "detail.valid": false
          }
        }
      ]
    },
    {
      "id": "C1.2",
      "text": "Список bad строится только из номеров ошибочных записей и упорядочен по возрастанию.",
      "check": "test",
      "why_check": "Событие сборки списка bad фиксирует источник индексов и порядок сортировки; отсутствие нарушения этих флагов показывает корректный состав и порядок bad.",
      "expect": [
        {
          "match": {
            "event": "APP.BAD_LIST_BUILT",
            "detail.only_rejected_indices": true,
            "detail.sorted_ascending": true,
            "detail.order": "index_asc"
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.BAD_LIST_BUILT",
            "detail.only_rejected_indices": false
          }
        },
        {
          "none": {
            "event": "APP.BAD_LIST_BUILT",
            "detail.sorted_ascending": false
          }
        },
        {
          "none": {
            "event": "APP.BAD_LIST_BUILT",
            "detail.only_rejected_indices": true,
            "detail.excluded_from_totals": false
          }
        }
      ]
    },
    {
      "id": "C1.3",
      "text": "Ошибочная запись не участвует в подсчёте часов и дней.",
      "check": "test",
      "why_check": "Записи с признаком ошибочности не должны порождать события учёта, а события дневных и итоговых агрегатов не должны помечать такие данные как учтённые.",
      "expect": [
        {
          "none": {
            "event": "APP.RECORD_COUNTED",
            "detail.valid": false
          }
        },
        {
          "none": {
            "event": "APP.RECORD_COUNTED",
            "detail.end_le_start": true
          }
        },
        {
          "match": {
            "event": "APP.BAD_LIST_BUILT",
            "detail.excluded_from_totals": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.DAY_TOTAL",
            "detail.contains_invalid_record": true
          }
        }
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C2.1",
      "text": "Каждая верная запись учитывается в часах ровно как источник рабочих часов.",
      "check": "test",
      "why_check": "Сверка флагов проверки и учёта показывает, что ни одна верная запись не осталась неучтённой и ни одна ошибочная запись не была учтена.",
      "expect": [
        {
          "match": {
            "event": "APP.RECORD_COUNTED",
            "detail.valid": true,
            "detail.contributes_hours": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.RECORD_VALIDATED",
            "detail.valid": true,
            "detail.counted": false
          }
        },
        {
          "none": {
            "event": "APP.RECORD_COUNTED",
            "detail.valid": false
          }
        }
      ]
    },
    {
      "id": "C2.2",
      "text": "Итоговые часы человека равны сумме часов всех его верных записей.",
      "check": "test",
      "why_check": "Событие итога человека указывает основание подсчёта и результат сверки, а событие сверки фиксирует нулевое расхождение между суммой верных записей и итогом.",
      "expect": [
        {
          "match": {
            "event": "APP.PERSON_TOTAL",
            "detail.hours_basis": "sum_valid_record_hours",
            "detail.hours_reconciled": true,
            "detail.unaccounted_valid_hours": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PERSON_TOTAL",
            "detail.hours_reconciled": false
          }
        },
        {
          "none": {
            "event": "APP.PERSON_TOTAL",
            "detail.unaccounted_valid_hours": {
              "gt": 0
            }
          }
        },
        {
          "match": {
            "event": "APP.TOTAL_RECONCILED",
            "detail.metric": "hours",
            "detail.basis": "sum_valid_record_hours",
            "detail.delta": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.TOTAL_RECONCILED",
            "detail.metric": "hours",
            "detail.delta": {
              "ne": 0
            }
          }
        }
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C3.1",
      "text": "Записи одного человека за один день сначала суммируются в общий дневной итог.",
      "check": "test",
      "why_check": "Дневной агрегат явно фиксирует группировку по человеку и дню, суммирование всех верных записей и порядок 'сначала сумма, затем сверхурочные'.",
      "expect": [
        {
          "match": {
            "event": "APP.DAY_TOTAL",
            "detail.grouping": "who_day",
            "detail.aggregation": "sum_then_overtime",
            "detail.all_valid_records_summed": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.DAY_TOTAL",
            "detail.all_valid_records_summed": false
          }
        },
        {
          "none": {
            "event": "APP.DAY_TOTAL",
            "detail.aggregation": {
              "ne": "sum_then_overtime"
            }
          }
        }
      ]
    },
    {
      "id": "C3.2",
      "text": "Сверхурочные считаются только как положительное превышение нормы за конкретный день.",
      "check": "test",
      "why_check": "Для каждого дневного итога проверяется корректность формулы и отсутствие отрицательных сверхурочных; это исключает превращение превышения в отрицательное значение.",
      "expect": [
        {
          "match": {
            "event": "APP.DAY_TOTAL",
            "detail.formula": "max(0,total_hours-norm)",
            "detail.formula_ok": true,
            "detail.overtime": {
              "gte": 0
            }
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.DAY_TOTAL",
            "detail.formula_ok": false
          }
        },
        {
          "none": {
            "event": "APP.DAY_TOTAL",
            "detail.overtime": {
              "lt": 0
            }
          }
        }
      ]
    },
    {
      "id": "C3.3",
      "text": "Недоработка другого дня не уменьшает сверхурочные, а итог по человеку равен сумме дневных сверхурочных.",
      "check": "test",
      "why_check": "Отсутствие междневного зачёта и нулевое расхождение итоговых сверхурочных с суммой дневных сверхурочных доказывают независимость дней.",
      "expect": [
        {
          "none": {
            "event": "APP.DAY_TOTAL",
            "detail.cross_day_offset": true
          }
        },
        {
          "none": {
            "event": "APP.DAY_TOTAL",
            "detail.underwork_offset": true
          }
        },
        {
          "match": {
            "event": "APP.TOTAL_RECONCILED",
            "detail.metric": "overtime",
            "detail.basis": "sum_day_overtime",
            "detail.delta": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.TOTAL_RECONCILED",
            "detail.metric": "overtime",
            "detail.delta": {
              "ne": 0
            }
          }
        }
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C4.1",
      "text": "Количество дней человека считается по разным верным рабочим дням без повторного учёта.",
      "check": "test",
      "why_check": "Итог человека фиксирует основание подсчёта дней и отсутствие повторно учтённых дней, а дневные агрегаты помечаются как уникальные по паре человек-день.",
      "expect": [
        {
          "match": {
            "event": "APP.PERSON_TOTAL",
            "detail.days_basis": "distinct_valid_days",
            "detail.days_reconciled": true,
            "detail.duplicate_days_counted": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PERSON_TOTAL",
            "detail.days_reconciled": false
          }
        },
        {
          "none": {
            "event": "APP.PERSON_TOTAL",
            "detail.duplicate_days_counted": {
              "gt": 0
            }
          }
        },
        {
          "none": {
            "event": "APP.DAY_TOTAL",
            "detail.day_counted_more_than_once": true
          }
        }
      ]
    },
    {
      "id": "C4.2",
      "text": "Каждый день учитывается только при наличии хотя бы одной верной записи и даёт вклад в число дней.",
      "check": "test",
      "why_check": "Дневные итоги не создаются для пустых или неверных данных, а у каждого включённого человека число дней положительно и согласовано с множеством верных дней.",
      "expect": [
        {
          "match": {
            "event": "APP.DAY_TOTAL",
            "detail.distinct_day_key": true,
            "detail.has_valid_record": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.DAY_TOTAL",
            "detail.has_valid_record": false
          }
        },
        {
          "none": {
            "event": "APP.PERSON_TOTAL",
            "detail.days": {
              "lte": 0
            }
          }
        }
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C5.1",
      "text": "В итоговый результат не попадает человек без единой верной записи.",
      "check": "test",
      "why_check": "Каждое событие итога человека содержит положительное число верных записей, а сводка сборки результата показывает нулевое число людей без верных записей, включённых в результат.",
      "expect": [
        {
          "none": {
            "event": "APP.PERSON_TOTAL",
            "detail.valid_record_count": {
              "lte": 0
            }
          }
        },
        {
          "none": {
            "event": "APP.PERSON_TOTAL",
            "detail.has_valid_record": false
          }
        },
        {
          "match": {
            "event": "APP.RESULT_ASSEMBLED",
            "detail.filter_rule": "requires_valid_record",
            "detail.zero_valid_people_included": 0,
            "detail.only_people_with_valid_records": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.RESULT_ASSEMBLED",
            "detail.zero_valid_people_included": {
              "gt": 0
            }
          }
        },
        {
          "none": {
            "event": "APP.RESULT_ASSEMBLED",
            "detail.only_people_with_valid_records": false
          }
        }
      ]
    }
  ]
}
>>>

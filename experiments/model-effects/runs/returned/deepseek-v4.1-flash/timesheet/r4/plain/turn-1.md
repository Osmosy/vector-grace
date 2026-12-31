<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 759, "completion_tokens": 7133, "total_tokens": 7892, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 5002}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00439365, "allowance": 0.00263619, "tokens": {"input": 759, "output": 7133, "reasoning": 5002, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Запись с концом не позже начала отклоняется, её индекс добавляется в bad, а часы и дни по ней не учитываются.",
      "check": "test",
      "why_check": "Событие отказа связывает проверку границ, индекс записи, попадание в bad и отсутствие вклада в итоги.",
      "expect": [
        {
          "match": {
            "event": "APP.RECORD.REJECTED",
            "detail.reason": "END_NOT_AFTER_START",
            "detail.index": {"exists": true},
            "detail.added_to_bad": true,
            "detail.included_in_hours": false,
            "detail.included_in_days": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.RECORD.REJECTED",
            "detail.reason": "END_NOT_AFTER_START",
            "detail.added_to_bad": false
          }
        },
        {
          "none": {
            "event": "APP.RECORD.ACCEPTED",
            "detail.end_lte_start": true
          }
        },
        {
          "none": {
            "event": "APP.DAY.AGGREGATED",
            "detail.invalid_records_included": {"gt": 0}
          }
        }
      ]
    },
    {
      "id": "C2",
      "text": "Индексы ошибочных записей в итоговом bad расположены по возрастанию и не содержат нарушений порядка.",
      "check": "test",
      "why_check": "Финальная проверка bad фиксирует возрастание, наличие отклонённого индекса и отсутствие обнаруженных инверсий.",
      "expect": [
        {
          "match": {
            "event": "APP.BAD.FINALIZED",
            "detail.ascending": true,
            "detail.contains_rejected_index": true,
            "detail.count": {"gte": 1}
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.BAD.ORDER.VIOLATION",
            "detail.detected": true
          }
        },
        {
          "none": {
            "event": "APP.BAD.FINALIZED",
            "detail.ascending": false
          }
        }
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "Каждая верная запись даёт положительную длительность и включается в сумму часов.",
      "check": "test",
      "why_check": "События принятых записей содержат вычисленную длительность и признак включения в часы.",
      "expect": [
        {
          "match": {
            "event": "APP.RECORD.ACCEPTED",
            "detail.duration": {"gt": 0},
            "detail.included_in_hours": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.RECORD.ACCEPTED",
            "detail.included_in_hours": false
          }
        },
        {
          "none": {
            "event": "APP.RECORD.REJECTED",
            "detail.included_in_hours": true
          }
        }
      ]
    },
    {
      "id": "C4",
      "text": "Итоговые часы человека равны сумме длительностей всех верных записей этого человека.",
      "check": "test",
      "why_check": "Агрегат человека фиксирует источник часов и результат сверки суммы с принятыми записями.",
      "expect": [
        {
          "match": {
            "event": "APP.PERSON.AGGREGATED",
            "detail.hours": {"gt": 0},
            "detail.hours_source": "SUM_VALID_RECORD_DURATIONS",
            "detail.hours_reconciled": true,
            "detail.valid_record_count": {"gte": 1}
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PERSON.AGGREGATED",
            "detail.hours_source": "INVALID_RECORDS"
          }
        },
        {
          "none": {
            "event": "APP.HOURS.RECONCILIATION",
            "detail.mismatch": true
          }
        }
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C5",
      "text": "Записи одного человека за один день сначала складываются, после чего переработка считается как превышение дневной суммы над нормой.",
      "check": "test",
      "why_check": "Дневной агрегат фиксирует число сложенных верных записей, дневную сумму, правило расчёта и неотрицательную переработку.",
      "expect": [
        {
          "match": {
            "event": "APP.DAY.AGGREGATED",
            "detail.who": {"exists": true},
            "detail.day": {"exists": true},
            "detail.valid_record_count": {"gte": 2},
            "detail.overtime_rule": "MAX_ZERO_SUMMED_DAY_HOURS_MINUS_NORM",
            "detail.overtime": {"gte": 0}
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.DAY.AGGREGATED",
            "detail.overtime": {"lt": 0}
          }
        }
      ]
    },
    {
      "id": "C6",
      "text": "Переработка человека суммируется только из дневных превышений, а недоработка других дней её не уменьшает.",
      "check": "test",
      "why_check": "Событие сверки переработки фиксирует суммирование дневных превышений без переноса дефицита; запрещённые корректировки отсутствуют.",
      "expect": [
        {
          "match": {
            "event": "APP.OVERTIME.RECONCILED",
            "detail.daily_overtime_summed": true,
            "detail.deficit_offset_applied": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.OVERTIME.RECONCILED",
            "detail.deficit_offset_applied": true
          }
        },
        {
          "none": {
            "event": "APP.PERSON.AGGREGATED",
            "detail.overtime_offsets_deficit": true
          }
        },
        {
          "none": {
            "event": "APP.PERSON.AGGREGATED",
            "detail.deficit_applied": true
          }
        }
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C7",
      "text": "Количество дней человека равно числу различных дней с верными записями, а не числу записей.",
      "check": "test",
      "why_check": "Счётчик дней фиксирует основание подсчёта и схлопывание нескольких записей одного дня; подсчёт по числу записей запрещён.",
      "expect": [
        {
          "match": {
            "event": "APP.PERSON.DAYS.COUNTED",
            "detail.distinct_days": {"gte": 1},
            "detail.basis": "DISTINCT_VALID_DAYS",
            "detail.same_day_records_collapsed": true
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.PERSON.AGGREGATED",
            "detail.days": {"gte": 1},
            "detail.days_basis": "DISTINCT_VALID_DAYS"
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PERSON.AGGREGATED",
            "detail.days_basis": "VALID_RECORD_COUNT"
          }
        },
        {
          "none": {
            "event": "APP.PERSON.DAYS.COUNTED",
            "detail.included_invalid_day": true
          }
        }
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C8",
      "text": "В итоговый people попадают только люди, имеющие хотя бы одну верную запись; люди без верных записей исключены.",
      "check": "test",
      "why_check": "Событие фильтрации фиксирует удаление людей с нулём верных записей, а среди итоговых людей нет записей с нулевым или отрицательным счётчиком.",
      "expect": [
        {
          "match": {
            "event": "APP.OUTPUT.PEOPLE.FILTERED",
            "detail.removed_zero_valid_people": true,
            "detail.final_contains_zero_valid": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.OUTPUT.PERSON",
            "detail.valid_record_count": {"lte": 0}
          }
        },
        {
          "none": {
            "event": "APP.PERSON.AGGREGATED",
            "detail.valid_record_count": {"lte": 0}
          }
        }
      ]
    }
  ]
}
>>>

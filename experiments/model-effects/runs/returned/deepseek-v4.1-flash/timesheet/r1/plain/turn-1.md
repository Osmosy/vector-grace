<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 759, "completion_tokens": 9991, "total_tokens": 10750, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 0, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 7837, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0122169, "allowance": 0.00733014, "tokens": {"input": 759, "output": 9991, "reasoning": 7837, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Номера ошибочных записей попадают в bad с нулевой нумерацией, без пропусков и по возрастанию.",
      "check": "test",
      "why_check": "Итоговое событие APP.BAD_FINAL сверяет bad с множеством отклонённых записей и фиксирует базовый индекс 0, уникальность и восходящий порядок.",
      "expect": [
        {
          "match": {
            "event": "APP.BAD_FINAL",
            "detail.index_base": 0,
            "detail.bad_equals_rejected_indices": true,
            "detail.sorted": "ascending",
            "detail.unique": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.BAD_FINAL",
            "detail.bad_equals_rejected_indices": false
          }
        }
      ]
    },
    {
      "id": "C2",
      "text": "Ошибочные записи не учитываются ни в часах, ни в днях.",
      "check": "test",
      "why_check": "APP.BAD_FINAL фиксирует исключение отклонённых записей, а запреты на агрегирование невалидных записей и на ненулевое число невалидных записей в дневных и личных итогах исключают их влияние.",
      "expect": [
        {
          "match": {
            "event": "APP.BAD_FINAL",
            "detail.rejected_excluded_from_totals": true,
            "detail.rejected_counted_in_totals": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.RECORD_AGGREGATED",
            "detail.valid": false
          }
        },
        {
          "none": {
            "event": "APP.DAY_TOTAL",
            "detail.invalid_records_count": {
              "gt": 0
            }
          }
        },
        {
          "none": {
            "event": "APP.PERSON_TOTAL",
            "detail.invalid_records_count": {
              "gt": 0
            }
          }
        }
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "hours человека равен сумме to - from по всем и только по верным записям.",
      "check": "test",
      "why_check": "APP.PEOPLE_FINAL фиксирует формулу и успешную сверку итогов со всеми агрегированными верными записями; запрет на неучтённую верную запись и на несовпадение личного итога исключает потерю или добавление часов.",
      "expect": [
        {
          "match": {
            "event": "APP.PEOPLE_FINAL",
            "detail.hours_formula": "sum(to_minus_from)_over_valid_records",
            "detail.hours_reconciled_all": true,
            "detail.hours_only_valid_records": true,
            "detail.total_hours_rejected_records_counted": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PEOPLE_FINAL",
            "detail.hours_reconciled_all": false
          }
        },
        {
          "none": {
            "event": "APP.PERSON_TOTAL",
            "detail.hours_equals_valid_sum": false
          }
        },
        {
          "none": {
            "event": "APP.RECORD_AGGREGATED",
            "detail.valid": true,
            "detail.counted_in_hours": false
          }
        }
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C4",
      "text": "Записи одного человека за один день складываются, а дневная переработка равна max(сумма часов за день - norm, 0).",
      "check": "test",
      "why_check": "APP.PEOPLE_FINAL фиксирует правило группировки и расчёта, а запреты на несовпадение дневного расчёта, отрицательную переработку и неверную группировку исключают ошибочные дневные итоги.",
      "expect": [
        {
          "match": {
            "event": "APP.PEOPLE_FINAL",
            "detail.day_grouping": "person_day",
            "detail.overtime_rule": "max(sum_valid_record_hours_for_person_day_minus_norm,0)",
            "detail.overtime_reconciled_all": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.DAY_TOTAL",
            "detail.overtime_consistent": false
          }
        },
        {
          "none": {
            "event": "APP.DAY_TOTAL",
            "detail.overtime": {
              "lt": 0
            }
          }
        },
        {
          "none": {
            "event": "APP.DAY_TOTAL",
            "detail.records_grouped_by_person_day": false
          }
        }
      ]
    },
    {
      "id": "C5",
      "text": "Недоработка в один день не уменьшает переработку в другой день.",
      "check": "test",
      "why_check": "APP.PEOPLE_FINAL требует, чтобы личная переработка была суммой дневных переработок и число междневных зачётов было нулевым; запреты исключают применение такого зачёта.",
      "expect": [
        {
          "match": {
            "event": "APP.PEOPLE_FINAL",
            "detail.person_overtime_equals_sum_daily_overtime": true,
            "detail.cross_day_underwork_offsets": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PEOPLE_FINAL",
            "detail.cross_day_underwork_offsets": {
              "gt": 0
            }
          }
        },
        {
          "none": {
            "event": "APP.PERSON_TOTAL",
            "detail.overtime_equals_sum_daily": false
          }
        },
        {
          "none": {
            "event": "APP.PERSON_TOTAL",
            "detail.cross_day_underwork_offset_applied": true
          }
        },
        {
          "none": {
            "event": "APP.DAY_TOTAL",
            "detail.underwork_from_other_day_applied": true
          }
        }
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C6",
      "text": "days равен числу разных дней, в которые у человека была хотя бы одна верная запись.",
      "check": "test",
      "why_check": "APP.PEOPLE_FINAL фиксирует подсчёт по множеству пар человек-день из верных записей и успешную сверку; запреты исключают повторный подсчёт дня и расхождение личного значения.",
      "expect": [
        {
          "match": {
            "event": "APP.PEOPLE_FINAL",
            "detail.days_basis": "distinct_person_day_valid_records",
            "detail.days_reconciled_all": true,
            "detail.days_duplicate_counted": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PEOPLE_FINAL",
            "detail.days_reconciled_all": false
          }
        },
        {
          "none": {
            "event": "APP.PERSON_TOTAL",
            "detail.days_equals_distinct_valid_days": false
          }
        },
        {
          "none": {
            "event": "APP.PERSON_TOTAL",
            "detail.duplicate_days_counted": {
              "gt": 0
            }
          }
        }
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C7",
      "text": "В people присутствуют только люди, имеющие хотя бы одну верную запись.",
      "check": "test",
      "why_check": "APP.PEOPLE_FINAL фиксирует формирование people только из ключей с верными записями и нулевое число пустых записей; запреты исключают личный итог с нулём верных записей и событие включения такого человека.",
      "expect": [
        {
          "match": {
            "event": "APP.PEOPLE_FINAL",
            "detail.people_source": "keys_with_at_least_one_valid_record",
            "detail.people_without_valid_records_count": 0,
            "detail.empty_people_entries_count": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PEOPLE_FINAL",
            "detail.people_without_valid_records_count": {
              "gt": 0
            }
          }
        },
        {
          "none": {
            "event": "APP.PERSON_TOTAL",
            "detail.valid_records_count": {
              "lte": 0
            }
          }
        },
        {
          "none": {
            "event": "APP.PERSON_TOTAL",
            "detail.emitted_for_person_with_valid_record": false
          }
        }
      ]
    }
  ]
}
>>>

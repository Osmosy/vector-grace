<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 759, "completion_tokens": 8464, "total_tokens": 9223, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 6222}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0103845, "allowance": 0.0062307, "tokens": {"input": 759, "output": 8464, "reasoning": 6222, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C-0001-1",
      "text": "Каждая запись, у которой конец не позже начала, помечается как ошибочная, попадает в bad и исключается из учёта часов и дней.",
      "check": "test",
      "why_check": "События APP.RECORD_CHECKED и APP.BAD_INDEX фиксируют результат проверки каждой записи, её номер и решение о включении в bad и учёт.",
      "expect": [
        {
          "match": {
            "event": "APP.RECORD_CHECKED",
            "detail.end_lte_start": true,
            "detail.in_bad": true,
            "detail.counted": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.RECORD_CHECKED",
            "detail.end_lte_start": true,
            "detail.in_bad": false
          }
        },
        {
          "none": {
            "event": "APP.RECORD_CHECKED",
            "detail.end_lte_start": true,
            "detail.counted": true
          }
        },
        {
          "none": {
            "event": "APP.RECORD_CHECKED",
            "detail.end_lte_start": true,
            "detail.counted_hours": {
              "gt": 0
            }
          }
        },
        {
          "match": {
            "event": "APP.BAD_INDEX",
            "detail.index": {
              "exists": true
            },
            "detail.zero_based": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.BAD_INDEX",
            "detail.zero_based": false
          }
        },
        {
          "none": {
            "event": "APP.RECORD_CHECKED",
            "detail.end_lte_start": false,
            "detail.in_bad": true
          }
        }
      ]
    },
    {
      "id": "C-0001-2",
      "text": "Номера ошибочных записей в итоговом bad записаны по возрастанию и считаются с нуля.",
      "check": "test",
      "why_check": "Итоговое событие APP.RESULT фиксирует проверку порядка bad и нумерации с нуля; отсутствие неуспешной проверки подтверждает корректность.",
      "expect": [
        {
          "match": {
            "event": "APP.RESULT",
            "detail.bad_order_ok": true,
            "detail.bad_indexing_zero_based": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.RESULT",
            "detail.bad_order_ok": false
          }
        }
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C-0002-1",
      "text": "В часах человека учитываются все верные записи и только они.",
      "check": "test",
      "why_check": "Каждая принятая запись получает отметку о включении в итог человека, а APP.PERSON_TOTAL содержит нулевую разницу между итоговыми часами и суммой часов принятых записей.",
      "expect": [
        {
          "match": {
            "event": "APP.RECORD_ACCEPTED",
            "detail.included_in_person_total": true,
            "detail.counted_hours": {
              "gt": 0
            }
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.RECORD_ACCEPTED",
            "detail.included_in_person_total": false
          }
        },
        {
          "match": {
            "event": "APP.PERSON_TOTAL",
            "detail.valid_record_count": {
              "gt": 0
            },
            "detail.hours_record_delta": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PERSON_TOTAL",
            "detail.hours_record_delta": {
              "ne": 0
            }
          }
        }
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C-0003-1",
      "text": "Записи одного человека за один день суммируются, после чего переработка за этот день считается как превышение суммарных часов над нормой.",
      "check": "test",
      "why_check": "APP.DAY_TOTAL содержит число вошедших в день записей, разницу часов с суммой записей и разницу переработки с формулой max(0, сумма_часов - норма).",
      "expect": [
        {
          "match": {
            "event": "APP.DAY_TOTAL",
            "detail.record_count": {
              "gt": 1
            },
            "detail.hours_record_delta": 0,
            "detail.overtime_formula_delta": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.DAY_TOTAL",
            "detail.hours_record_delta": {
              "ne": 0
            }
          }
        },
        {
          "none": {
            "event": "APP.DAY_TOTAL",
            "detail.overtime_formula_delta": {
              "ne": 0
            }
          }
        },
        {
          "none": {
            "event": "APP.DAY_TOTAL",
            "detail.day_overtime": {
              "lt": 0
            }
          }
        }
      ]
    },
    {
      "id": "C-0003-2",
      "text": "Недоработка в один день не уменьшает переработку, накопленную в другой день.",
      "check": "test",
      "why_check": "События APP.DAY_TOTAL показывают нулевую переработку в неполный день, а APP.PERSON_TOTAL фиксирует нулевую разницу между общей переработкой и суммой дневных переработок и отсутствие меж­дневного уменьшения.",
      "expect": [
        {
          "match": {
            "event": "APP.DAY_TOTAL",
            "detail.under_norm": true,
            "detail.day_overtime": 0
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.PERSON_TOTAL",
            "detail.has_over_norm_day": true,
            "detail.has_under_norm_day": true,
            "detail.overtime_delta_from_days": 0,
            "detail.overtime": {
              "gt": 0
            }
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PERSON_TOTAL",
            "detail.overtime_delta_from_days": {
              "ne": 0
            }
          }
        },
        {
          "none": {
            "event": "APP.PERSON_TOTAL",
            "detail.cross_day_reduction_applied": true
          }
        }
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C-0004-1",
      "text": "days равен количеству разных дней, в которые человек имел верные записи, а не количеству записей или дневных итогов-дублей.",
      "check": "test",
      "why_check": "APP.DAY_TOTAL не содержит дублей дня одного человека, а APP.PERSON_TOTAL содержит нулевую разницу между days и числом различных дней и демонстрирует человека с несколькими разными днями.",
      "expect": [
        {
          "none": {
            "event": "APP.DAY_TOTAL",
            "detail.duplicate_day_summary": true
          }
        },
        {
          "match": {
            "event": "APP.PERSON_TOTAL",
            "detail.distinct_day_count": {
              "gt": 1
            },
            "detail.days_delta_from_distinct_days": 0,
            "detail.days": {
              "gt": 0
            }
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PERSON_TOTAL",
            "detail.days_delta_from_distinct_days": {
              "ne": 0
            }
          }
        }
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C-0005-1",
      "text": "Человек без единой верной записи исключается из people.",
      "check": "test",
      "why_check": "APP.PERSON_EXCLUDED фиксирует исключение кандидата с нулём верных записей, а проверки отсутствия таких людей в APP.OUTPUT_PERSON и APP.PERSON_TOTAL подтверждают, что они не попали в результат.",
      "expect": [
        {
          "match": {
            "event": "APP.PERSON_EXCLUDED",
            "detail.valid_record_count": 0,
            "detail.included_in_people": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PERSON_EXCLUDED",
            "detail.valid_record_count": 0,
            "detail.included_in_people": true
          }
        },
        {
          "none": {
            "event": "APP.OUTPUT_PERSON",
            "detail.valid_record_count": 0
          }
        },
        {
          "none": {
            "event": "APP.OUTPUT_PERSON",
            "detail.days": 0
          }
        },
        {
          "none": {
            "event": "APP.PERSON_TOTAL",
            "detail.valid_record_count": 0
          }
        }
      ]
    }
  ]
}
>>>

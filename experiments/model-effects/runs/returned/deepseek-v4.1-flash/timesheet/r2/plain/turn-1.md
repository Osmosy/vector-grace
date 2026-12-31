<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 759, "completion_tokens": 9578, "total_tokens": 10337, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 7413}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0117213, "allowance": 0.00703278, "tokens": {"input": 759, "output": 9578, "reasoning": 7413, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Каждая запись проверяется по правилу «конец строго позже начала»; ошибочная запись получает причину END_NOT_AFTER_START, признак counted=false и не участвует в начислениях.",
      "check": "test",
      "why_check": "Событие проверки фиксирует применённое правило, событие отказа содержит причину и counted=false, а отсутствие ACCEPTED и HOURS.ADDED для valid=false доказывает, что ошибочная запись не попала в расчёт.",
      "expect": [
        {
          "match": {
            "event": "APP.RECORD.CHECKED",
            "detail.rule": "END_GT_START"
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.RECORD.REJECTED",
            "detail.counted": true
          }
        },
        {
          "none": {
            "event": "APP.RECORD.ACCEPTED",
            "detail.valid": false
          }
        },
        {
          "none": {
            "event": "APP.PERSON.HOURS.ADDED",
            "detail.valid": false
          }
        }
      ]
    },
    {
      "id": "C2",
      "text": "В итоговый bad входят все и только отклонённые номера записей, без повторов и по возрастанию.",
      "check": "test",
      "why_check": "APP.BAD.AUDIT формируется после сверки bad со списком отклонённых записей и фиксирует полноту, отсутствие лишних элементов и сортировку.",
      "expect": [
        {
          "match": {
            "event": "APP.BAD.AUDIT",
            "detail.sorted": true,
            "detail.only_rejected": true,
            "detail.all_rejected_included": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.BAD.AUDIT",
            "detail.sorted": false
          }
        },
        {
          "none": {
            "event": "APP.BAD.AUDIT",
            "detail.only_rejected": false
          }
        },
        {
          "none": {
            "event": "APP.BAD.AUDIT",
            "detail.all_rejected_included": false
          }
        }
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "hours человека равен сумме часов всех его верных записей.",
      "check": "test",
      "why_check": "Каждая верная запись отдельно добавляет часы, а APP.HOURS.AUDIT подтверждает, что итоговые значения people.hours сверены с суммой только верных записей.",
      "expect": [
        {
          "match": {
            "event": "APP.PERSON.HOURS.ADDED",
            "detail.valid": true,
            "detail.hours": {
              "gt": 0
            }
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.HOURS.AUDIT",
            "detail.reconciled": true,
            "detail.only_valid_records": true,
            "detail.sum_matches_person_totals": true
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.PERSON.TOTAL",
            "detail.hours": {
              "gt": 0
            }
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PERSON.HOURS.ADDED",
            "detail.valid": false
          }
        }
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C4",
      "text": "Для каждого человека и дня верные записи сначала суммируются, после чего overtime считается как max(0, сумма дня - norm).",
      "check": "test",
      "why_check": "APP.DAY.TOTAL содержит итог дня и неотрицательный overtime, вычисленный после агрегации, а APP.OVERTIME.AUDIT подтверждает применение этой формулы ко всем дням.",
      "expect": [
        {
          "match": {
            "event": "APP.DAY.TOTAL",
            "detail.aggregated_before_overtime": true,
            "detail.formula": "MAX(0,DAY_TOTAL-NORM)",
            "detail.overtime": {
              "gte": 0
            }
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.OVERTIME.AUDIT",
            "detail.daily_aggregation_before_overtime": true,
            "detail.formula": "MAX(0,DAY_TOTAL-NORM)",
            "detail.all_days_checked": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.DAY.TOTAL",
            "detail.overtime": {
              "lt": 0
            }
          }
        },
        {
          "none": {
            "event": "APP.OVERTIME.AUDIT",
            "detail.daily_aggregation_before_overtime": false
          }
        }
      ]
    },
    {
      "id": "C5",
      "text": "Недоработка одного дня не уменьшает overtime другого дня; межсуточная компенсация не применяется.",
      "check": "test",
      "why_check": "APP.OVERTIME.AUDIT отдельно подтверждает отсутствие межсуточной компенсации и изоляцию недоработки по дням, а события смещения с cross_day=true запрещены.",
      "expect": [
        {
          "match": {
            "event": "APP.OVERTIME.AUDIT",
            "detail.cross_day_offset": false,
            "detail.underwork_offset": false,
            "detail.underwork_isolated": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.OVERTIME.OFFSET.APPLIED",
            "detail.cross_day": true
          }
        },
        {
          "none": {
            "event": "APP.OVERTIME.OFFSET.APPLIED",
            "detail.from_underwork_day": true
          }
        }
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C6",
      "text": "days равен числу уникальных дней работы человека; несколько записей в один день считаются одним днём.",
      "check": "test",
      "why_check": "Уникальный день фиксируется отдельным событием один раз, а аудит сверяет days с множеством уникальных пар человек-день и запрещает подсчёт по числу записей.",
      "expect": [
        {
          "match": {
            "event": "APP.PERSON.DAY.COUNTED",
            "detail.counted_once": true
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.DAY.AUDIT",
            "detail.distinct_by_who_day": true,
            "detail.duplicates_not_counted": true,
            "detail.days_match_unique": true
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.PERSON.TOTAL",
            "detail.days": {
              "gte": 1
            },
            "detail.days_source": "UNIQUE_DAYS"
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PERSON.TOTAL",
            "detail.days_source": "RECORD_COUNT"
          }
        },
        {
          "none": {
            "event": "APP.PERSON.TOTAL",
            "detail.days": {
              "lt": 0
            }
          }
        }
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C7",
      "text": "В people включаются только люди хотя бы с одной верной записью; человек без единой верной записи отсутствует в people и не получает итоговой записи.",
      "check": "test",
      "why_check": "APP.PEOPLE.AUDIT подтверждает, что все включённые люди имеют верные записи и среди них нет людей без valid-дней, а отсутствие PERSON.TOTAL с valid_days=0 или пустыми часами показывает, что такие люди не попали в результат.",
      "expect": [
        {
          "match": {
            "event": "APP.PEOPLE.AUDIT",
            "detail.only_persons_with_valid_records": true,
            "detail.persons_without_valid_records": 0,
            "detail.valid_persons_only": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PERSON.TOTAL",
            "detail.valid_days": 0
          }
        },
        {
          "none": {
            "event": "APP.PERSON.TOTAL",
            "detail.hours": {
              "lte": 0
            }
          }
        },
        {
          "none": {
            "event": "APP.PERSON.TOTAL",
            "detail.included_without_valid_records": true
          }
        }
      ]
    }
  ]
}
>>>

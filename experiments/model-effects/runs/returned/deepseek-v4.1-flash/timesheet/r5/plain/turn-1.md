<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 759, "completion_tokens": 9294, "total_tokens": 10053, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 0, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 6713, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00569025, "allowance": 0.00341415, "tokens": {"input": 759, "output": 9294, "reasoning": 6713, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Запись с концом не позже начала фиксируется как отклонённая и не попадает в учёт часов и дней.",
      "check": "test",
      "why_check": "Событие APP.RECORD_REJECTED с причиной END_NOT_AFTER_START и флагами исключения из часов и дней доказывает обработку ошибки; отсутствие принятых записей с неположительной длительностью и с той же причиной исключает их случайный учёт.",
      "expect": [
        {
          "match": {
            "event": "APP.RECORD_REJECTED",
            "detail.reason": "END_NOT_AFTER_START",
            "detail.included_hours": false,
            "detail.included_days": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.RECORD_ACCEPTED",
            "detail.reason": "END_NOT_AFTER_START"
          }
        },
        {
          "none": {
            "event": "APP.RECORD_ACCEPTED",
            "detail.duration": {"lte": 0}
          }
        }
      ]
    },
    {
      "id": "C2",
      "text": "Список bad содержит все и только отклонённые номера, нумерация начинается с нуля и порядок возрастает.",
      "check": "test",
      "why_check": "APP.BAD_ENTRY фиксирует каждый номер как источник из отклонённых записей, а APP.BAD_FINAL содержит проверенные свойства итогового списка: нумерацию с нуля, сортировку, полноту и отсутствие верных записей; отрицательные проверки исключают нарушение любого свойства.",
      "expect": [
        {
          "match": {
            "event": "APP.BAD_ENTRY",
            "detail.index": {"gte": 0},
            "detail.source": "REJECTED"
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.BAD_FINAL",
            "detail.zero_based": true,
            "detail.sorted_ascending": true,
            "detail.contains_all_rejected": true,
            "detail.excludes_valid": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.BAD_ENTRY",
            "detail.source": {"ne": "REJECTED"}
          }
        },
        {
          "none": {
            "event": "APP.BAD_FINAL",
            "detail.zero_based": false
          }
        },
        {
          "none": {
            "event": "APP.BAD_FINAL",
            "detail.sorted_ascending": false
          }
        },
        {
          "none": {
            "event": "APP.BAD_FINAL",
            "detail.contains_all_rejected": false
          }
        },
        {
          "none": {
            "event": "APP.BAD_FINAL",
            "detail.excludes_valid": false
          }
        }
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "Каждая верная запись регистрируется с положительной длительностью и включается в расчёт часов.",
      "check": "test",
      "why_check": "APP.RECORD_ACCEPTED содержит длительность верной записи и флаг включения в часы; отсутствие записей с неположительной длительностью или с отключённым включением показывает, что учитываются все и только верные записи.",
      "expect": [
        {
          "match": {
            "event": "APP.RECORD_ACCEPTED",
            "detail.duration": {"gt": 0},
            "detail.included_hours": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.RECORD_ACCEPTED",
            "detail.duration": {"lte": 0}
          }
        },
        {
          "none": {
            "event": "APP.RECORD_ACCEPTED",
            "detail.included_hours": false
          }
        }
      ]
    },
    {
      "id": "C4",
      "text": "Итоговые часы человека равны сумме длительностей всех его верных записей.",
      "check": "test",
      "why_check": "В APP.PERSON_TOTAL поле hours_delta — разность между выходными часами и суммой принятых длительностей; delta=0 при наличии принятых записей доказывает равенство, а запрет ненулевой delta и отрицательных часов исключает расхождения.",
      "expect": [
        {
          "match": {
            "event": "APP.PERSON_TOTAL",
            "detail.hours_delta": 0,
            "detail.accepted_records": {"gt": 0}
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PERSON_TOTAL",
            "detail.hours_delta": {"ne": 0}
          }
        },
        {
          "none": {
            "event": "APP.PERSON_TOTAL",
            "detail.hours": {"lt": 0}
          }
        }
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C5",
      "text": "Записи одного человека за один день складываются, а переработка за день считается только сверх нормы.",
      "check": "test",
      "why_check": "APP.DAY_TOTAL фиксирует число сложенных записей и нулевые расхождения между итогом дня и суммой записей, а также между переработкой и превышением дня над нормой; наличие положительной переработки подтверждает её расчёт, а запрет отрицательной и ненулевой ошибки — корректность.",
      "expect": [
        {
          "match": {
            "event": "APP.DAY_TOTAL",
            "detail.record_count": {"gt": 0},
            "detail.hours_delta": 0,
            "detail.overtime_delta": 0
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.DAY_TOTAL",
            "detail.overtime": {"gt": 0}
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.DAY_TOTAL",
            "detail.record_count": {"lte": 0}
          }
        },
        {
          "none": {
            "event": "APP.DAY_TOTAL",
            "detail.hours_delta": {"ne": 0}
          }
        },
        {
          "none": {
            "event": "APP.DAY_TOTAL",
            "detail.overtime_delta": {"ne": 0}
          }
        },
        {
          "none": {
            "event": "APP.DAY_TOTAL",
            "detail.overtime": {"lt": 0}
          }
        }
      ]
    },
    {
      "id": "C6",
      "text": "Переработка человека равна сумме дневных переработок и не уменьшается недоработкой в другие дни.",
      "check": "test",
      "why_check": "В APP.PERSON_TOTAL overtime_delta является разностью между итоговой переработкой и суммой дневных переработок, а cross_day_underwork_offset — величиной междневного вычитания; оба значения должны быть нулевыми.",
      "expect": [
        {
          "match": {
            "event": "APP.PERSON_TOTAL",
            "detail.overtime_delta": 0,
            "detail.cross_day_underwork_offset": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PERSON_TOTAL",
            "detail.overtime_delta": {"ne": 0}
          }
        },
        {
          "none": {
            "event": "APP.PERSON_TOTAL",
            "detail.cross_day_underwork_offset": {"gt": 0}
          }
        },
        {
          "none": {
            "event": "APP.PERSON_TOTAL",
            "detail.overtime": {"lt": 0}
          }
        }
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C7",
      "text": "Число дней человека равно числу различных дней с верными записями.",
      "check": "test",
      "why_check": "APP.PERSON_TOTAL содержит days_delta — разность выходного числа дней и количества уникальных рабочих дней — и флаг distinct_days_only; нулевая разность и истинный флаг при положительном числе дней доказывают подсчёт именно разных дней.",
      "expect": [
        {
          "match": {
            "event": "APP.PERSON_TOTAL",
            "detail.days": {"gt": 0},
            "detail.days_delta": 0,
            "detail.distinct_days_only": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PERSON_TOTAL",
            "detail.days": {"lte": 0}
          }
        },
        {
          "none": {
            "event": "APP.PERSON_TOTAL",
            "detail.days_delta": {"ne": 0}
          }
        },
        {
          "none": {
            "event": "APP.PERSON_TOTAL",
            "detail.distinct_days_only": false
          }
        }
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C8",
      "text": "В people присутствуют только люди, имеющие хотя бы одну верную запись.",
      "check": "test",
      "why_check": "Все APP.PERSON_TOTAL имеют положительное число принятых записей; отсутствуют записи с нулевым числом верных записей или ложным флагом их наличия; APP.RESULT_FINAL подтверждает нулевое количество людей без верных записей, исключённых из результата.",
      "expect": [
        {
          "match": {
            "event": "APP.PERSON_TOTAL",
            "detail.accepted_records": {"gt": 0},
            "detail.has_valid_record": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PERSON_TOTAL",
            "detail.accepted_records": {"lte": 0}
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
            "event": "APP.RESULT_FINAL",
            "detail.people_without_valid_records": 0,
            "detail.empty_people_included": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.RESULT_FINAL",
            "detail.people_without_valid_records": {"gt": 0}
          }
        },
        {
          "none": {
            "event": "APP.RESULT_FINAL",
            "detail.empty_people_included": true
          }
        }
      ]
    }
  ]
}
>>>

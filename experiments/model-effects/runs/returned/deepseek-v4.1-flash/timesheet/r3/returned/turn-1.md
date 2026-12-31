<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 759, "completion_tokens": 8197, "total_tokens": 8956, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 256, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 4683, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00998884, "allowance": 0.0059933, "tokens": {"input": 503, "output": 8197, "reasoning": 4683, "cache_read": 256, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Каждая запись классифицируется; при duration <= 0 запись помечается ошибочной и не учитывается.",
      "check": "test",
      "why_check": "Событие классификации содержит вычисленную длительность, признак валидности и признак включения в расчёт, поэтому по логу видно и criterion, и исключение ошибочной записи из расчёта.",
      "expect": [
        {
          "match": {
            "event": "APP.RECORD.VALIDATED",
            "detail.duration": {"lte": 0},
            "detail.valid": false,
            "detail.counted": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.RECORD.VALIDATED",
            "detail.duration": {"lte": 0},
            "detail.valid": true
          }
        },
        {
          "none": {
            "event": "APP.RECORD.VALIDATED",
            "detail.duration": {"lte": 0},
            "detail.counted": true
          }
        }
      ]
    },
    {
      "id": "C2",
      "text": "Номер каждой ошибочной записи добавляется в bad; верные записи в bad не попадают.",
      "check": "test",
      "why_check": "Событие добавления в bad содержит индекс, длительность и признак валидности; наличие события для ошибочной записи и отсутствие событий для верных доказывают состав bad.",
      "expect": [
        {
          "match": {
            "event": "APP.BAD.ADDED",
            "detail.index": {"exists": true},
            "detail.valid": false,
            "detail.duration": {"lte": 0}
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.BAD.ADDED",
            "detail.valid": true
          }
        },
        {
          "none": {
            "event": "APP.BAD.ADDED",
            "detail.duration": {"gt": 0}
          }
        }
      ]
    },
    {
      "id": "C3",
      "text": "Ошибочные записи не входят ни в часовые, ни в дневные агрегаты.",
      "check": "test",
      "why_check": "Итоговые события содержат счётчик учтённых ошибочных записей; отсутствие ненулевого счётчика подтверждает, что они не повлияли на агрегаты.",
      "expect": [
        {
          "none": {
            "event": "APP.DAY.TOTAL",
            "detail.invalid_records_counted": {"gt": 0}
          }
        },
        {
          "none": {
            "event": "APP.PERSON.SUMMARY",
            "detail.invalid_records_counted": {"gt": 0}
          }
        }
      ]
    },
    {
      "id": "C4",
      "text": "Итоговый список bad отсортирован по возрастанию номеров.",
      "check": "test",
      "why_check": "Событие финализации bad содержит флаг проверки сортировки и итоговое количество элементов; отсутствие ложного флага подтверждает порядок.",
      "expect": [
        {
          "match": {
            "event": "APP.BAD.FINALIZED",
            "detail.sorted_ascending": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.BAD.FINALIZED",
            "detail.sorted_ascending": false
          }
        }
      ]
    },
    {
      "id": "C5",
      "text": "Каждая входная запись была классифицирована, то есть ошибочная запись не может быть незаметно пропущена.",
      "check": "test",
      "why_check": "Аудит полноты связывает число входных записей с числом событий классификации; флаг подтверждает, что все записи прошли проверку.",
      "expect": [
        {
          "match": {
            "event": "APP.INPUT.AUDITED",
            "detail.all_records_classified": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.INPUT.AUDITED",
            "detail.all_records_classified": false
          }
        }
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C1",
      "text": "Все верные записи включаются в расчёт, а часы верной записи равны to - from.",
      "check": "test",
      "why_check": "Событие проверки содержит положительную длительность и флаг включения; отсутствие верной записи с counted=false доказывает полноту учёта.",
      "expect": [
        {
          "match": {
            "event": "APP.RECORD.VALIDATED",
            "detail.valid": true,
            "detail.counted": true,
            "detail.duration": {"gt": 0}
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.RECORD.VALIDATED",
            "detail.valid": true,
            "detail.counted": false
          }
        }
      ]
    },
    {
      "id": "C2",
      "text": "Итоговые часы человека равны сумме часов всех его верных записей.",
      "check": "test",
      "why_check": "Событие итога содержит часы человека, а отдельный аудит сравнивает их с независимо подсчитанной суммой верных записей; положительный флаг является проверкой равенства.",
      "expect": [
        {
          "match": {
            "event": "APP.PERSON.SUMMARY",
            "detail.hours": {"exists": true},
            "detail.valid_record_count": {"gte": 1}
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.PERSON.AUDITED",
            "detail.hours_equal_valid_record_sum": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PERSON.AUDITED",
            "detail.hours_equal_valid_record_sum": false
          }
        },
        {
          "none": {
            "event": "APP.PERSON.SUMMARY",
            "detail.hours": {"lt": 0}
          }
        }
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C1",
      "text": "Записи одного человека за один день сначала складываются, и только затем определяется переработка.",
      "check": "test",
      "why_check": "Дневной итог содержит число объединённых записей и правило расчёта, а дневной аудит содержит флаг объединения до расчёта переработки.",
      "expect": [
        {
          "match": {
            "event": "APP.DAY.TOTAL",
            "detail.record_count": {"gte": 2},
            "detail.overtime_rule": "SUM_THEN_EXCESS_OVER_NORM",
            "detail.norm": {"exists": true}
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.DAY.AUDITED",
            "detail.records_combined_before_overtime": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.DAY.AUDITED",
            "detail.records_combined_before_overtime": false
          }
        },
        {
          "none": {
            "event": "APP.DAY.TOTAL",
            "detail.overtime_rule": {"ne": "SUM_THEN_EXCESS_OVER_NORM"}
          }
        }
      ]
    },
    {
      "id": "C2",
      "text": "Переработка за день равна max(0, суммарные часы дня - norm) и никогда не отрицательна.",
      "check": "test",
      "why_check": "Дневной итог содержит переработку и норму, а аудит содержит результат проверки формулы; отсутствие отрицательных значений и ложных результатов подтверждает правило.",
      "expect": [
        {
          "match": {
            "event": "APP.DAY.TOTAL",
            "detail.overtime": {"gte": 0}
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.DAY.TOTAL",
            "detail.overtime": {"lt": 0}
          }
        },
        {
          "match": {
            "event": "APP.DAY.AUDITED",
            "detail.overtime_equals_positive_excess": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.DAY.AUDITED",
            "detail.overtime_equals_positive_excess": false
          }
        }
      ]
    },
    {
      "id": "C3",
      "text": "Итоговая переработка человека равна сумме переработок по его дням; недоработка одного дня не уменьшает переработку другого дня.",
      "check": "test",
      "why_check": "Суммирование только неотрицательных дневных переработок фиксируется отдельным аудитом итога человека; отсутствие отрицательной итоговой переработки исключает взаимозачёт дней.",
      "expect": [
        {
          "match": {
            "event": "APP.PERSON.AUDITED",
            "detail.overtime_equals_day_overtime_sum": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PERSON.AUDITED",
            "detail.overtime_equals_day_overtime_sum": false
          }
        },
        {
          "none": {
            "event": "APP.PERSON.SUMMARY",
            "detail.overtime": {"lt": 0}
          }
        }
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C1",
      "text": "Количество дней человека равно числу различных дней, которые он работал, а не числу его записей.",
      "check": "test",
      "why_check": "Аудит сравнивает дневной показатель человека с множеством ключей день-человек из дневных итогов и фиксирует результат проверки.",
      "expect": [
        {
          "match": {
            "event": "APP.PERSON.AUDITED",
            "detail.days_equal_distinct_worked_days": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PERSON.AUDITED",
            "detail.days_equal_distinct_worked_days": false
          }
        }
      ]
    },
    {
      "id": "C2",
      "text": "У каждого человека в итоговом выходе days положителен и присутствует в сводке.",
      "check": "test",
      "why_check": "Событие итогового человека содержит days; наличие положительного значения и отсутствие нулевых или отрицательных значений подтверждают корректность показателя для всех выведенных людей.",
      "expect": [
        {
          "match": {
            "event": "APP.PERSON.SUMMARY",
            "detail.days": {"gte": 1}
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PERSON.SUMMARY",
            "detail.days": {"lt": 1}
          }
        }
      ]
    },
    {
      "id": "C3",
      "text": "Дневные агрегаты уникальны по паре человек-день.",
      "check": "test",
      "why_check": "Событие аудита проверяет уникальность ключей дневных агрегатов; положительный флаг и отсутствие отрицательного подтверждают, что один день не посчитан несколько раз.",
      "expect": [
        {
          "match": {
            "event": "APP.DAYS.AUDITED",
            "detail.day_keys_unique": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.DAYS.AUDITED",
            "detail.day_keys_unique": false
          }
        }
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C1",
      "text": "В people присутствует только человек хотя бы с одной верной записью.",
      "check": "test",
      "why_check": "Сводка человека содержит число его верных записей; положительное значение у каждой сводки и отсутствие сводок с нулём или отрицательным значением доказывают условие включения.",
      "expect": [
        {
          "match": {
            "event": "APP.PERSON.SUMMARY",
            "detail.valid_record_count": {"gte": 1}
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PERSON.SUMMARY",
            "detail.valid_record_count": {"lte": 0}
          }
        }
      ]
    },
    {
      "id": "C2",
      "text": "Человек без единой верной записи фиксируется как исключённый и не получает итоговую сводку.",
      "check": "test",
      "why_check": "Событие исключения указывает причину и отсутствие вывода; отсутствие сводки с той же причиной подтверждает, что такой человек не попал в people.",
      "expect": [
        {
          "match": {
            "event": "APP.PERSON.SKIPPED",
            "detail.reason": "NO_VALID_RECORDS",
            "detail.output_emitted": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PERSON.SKIPPED",
            "detail.output_emitted": true
          }
        },
        {
          "none": {
            "event": "APP.PERSON.SUMMARY",
            "detail.reason": "NO_VALID_RECORDS"
          }
        }
      ]
    },
    {
      "id": "C3",
      "text": "Выходной аудит подтверждает, что ни один человек без верных записей не был выведен.",
      "check": "test",
      "why_check": "Итоговое событие содержит флаг проверки отсутствия пустых людей в people и счётчик таких людей.",
      "expect": [
        {
          "match": {
            "event": "APP.OUTPUT.AUDITED",
            "detail.people_without_valid_records_emitted": 0,
            "detail.no_empty_people_in_output": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.OUTPUT.AUDITED",
            "detail.people_without_valid_records_emitted": {"gt": 0}
          }
        },
        {
          "none": {
            "event": "APP.OUTPUT.AUDITED",
            "detail.no_empty_people_in_output": false
          }
        }
      ]
    }
  ]
}
>>>

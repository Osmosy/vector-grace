<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 759, "completion_tokens": 11331, "total_tokens": 12090, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 512, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 7884, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00683719, "allowance": 0.00410231, "tokens": {"input": 247, "output": 11331, "reasoning": 7884, "cache_read": 512, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Каждая запись с концом не позже начала отклоняется, получает номер в bad и не влияет на часы и дни.",
      "check": "test",
      "why_check": "Событие отклонения показывает те же признаки, по которым запись ошибочна, а отсутствие противоречащих событий подтверждает, что она не была принята и не учтена.",
      "expect": [
        {
          "match": {
            "event": "APP.REJECTED",
            "detail.endAfterStart": false,
            "detail.inBad": true,
            "detail.zeroBased": true,
            "detail.index": {"gte": 0},
            "detail.hoursCounted": 0,
            "detail.dayCounted": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.REJECTED",
            "detail.endAfterStart": false,
            "detail.inBad": false
          }
        },
        {
          "none": {
            "event": "APP.REJECTED",
            "detail.endAfterStart": false,
            "detail.hoursCounted": {"gt": 0}
          }
        },
        {
          "none": {
            "event": "APP.REJECTED",
            "detail.endAfterStart": false,
            "detail.dayCounted": true
          }
        },
        {
          "none": {
            "event": "APP.ACCEPTED",
            "detail.endAfterStart": false
          }
        }
      ]
    },
    {
      "id": "C2",
      "text": "Итоговый список bad содержит все отклонённые нумерованные записи по возрастанию, без дублей и лишних записей.",
      "check": "test",
      "why_check": "Итоговое событие списка bad фиксирует порядок, полноту, нумерацию с нуля, отсутствие дублей и отсутствие лишних элементов; обратные признаки запрещены.",
      "expect": [
        {
          "match": {
            "event": "APP.BADLIST",
            "detail.sortedAscending": true,
            "detail.containsAllRejected": true,
            "detail.containsOnlyRejected": true,
            "detail.zeroBased": true,
            "detail.hasDuplicates": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.BADLIST",
            "detail.sortedAscending": false
          }
        },
        {
          "none": {
            "event": "APP.BADLIST",
            "detail.containsAllRejected": false
          }
        },
        {
          "none": {
            "event": "APP.BADLIST",
            "detail.containsOnlyRejected": false
          }
        },
        {
          "none": {
            "event": "APP.BADLIST",
            "detail.zeroBased": false
          }
        },
        {
          "none": {
            "event": "APP.BADLIST",
            "detail.hasDuplicates": true
          }
        }
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "В часы добавляется положительная длительность каждой верной записи и не добавляется ничего из ошибочных записей.",
      "check": "test",
      "why_check": "События добавления часов содержат признак верной записи и положительную дельту; событий с неверной записью или неположительной дельтой быть не должно.",
      "expect": [
        {
          "match": {
            "event": "APP.HOURSADDED",
            "detail.recordValid": true,
            "detail.counted": true,
            "detail.source": "VALID_RECORD",
            "detail.delta": {"gt": 0}
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.HOURSADDED",
            "detail.recordValid": false
          }
        },
        {
          "none": {
            "event": "APP.HOURSADDED",
            "detail.counted": true,
            "detail.delta": {"lte": 0}
          }
        }
      ]
    },
    {
      "id": "C4",
      "text": "Итоговые часы каждого человека равны сумме часов только по верным записям.",
      "check": "test",
      "why_check": "Сводка человека фиксирует выполненную сверку и нулевой вклад ошибочных записей; противоречащие признаки сверки запрещены.",
      "expect": [
        {
          "match": {
            "event": "APP.PERSONSUMMARY",
            "detail.hours": {"gt": 0},
            "detail.hoursReconciled": true,
            "detail.hoursFromValidOnly": true,
            "detail.invalidHoursAdded": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PERSONSUMMARY",
            "detail.hoursReconciled": false
          }
        },
        {
          "none": {
            "event": "APP.PERSONSUMMARY",
            "detail.hoursFromValidOnly": false
          }
        },
        {
          "none": {
            "event": "APP.PERSONSUMMARY",
            "detail.invalidHoursAdded": {"gt": 0}
          }
        }
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C5",
      "text": "Для каждого рабочего дня часы агрегируются и сравниваются с дневной нормой; сверхурочные неотрицательны и равны превышению нормы.",
      "check": "test",
      "why_check": "Событие дневной агрегации видно с признаками применения нормы и проверенной формулы, а отрицательные или непроверенные сверхурочные запрещены.",
      "expect": [
        {
          "match": {
            "event": "APP.DAYAGGREGATED",
            "detail.validRecordCount": {"gte": 1},
            "detail.sumBeforeOvertime": true,
            "detail.normApplied": true,
            "detail.formulaVerified": true,
            "detail.overtime": {"gte": 0}
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.DAYAGGREGATED",
            "detail.formulaVerified": false
          }
        },
        {
          "none": {
            "event": "APP.DAYAGGREGATED",
            "detail.overtime": {"lt": 0}
          }
        }
      ]
    },
    {
      "id": "C6",
      "text": "Несколько верных записей за один день сначала складываются, и только затем определяется превышение нормы.",
      "check": "test",
      "why_check": "В логе присутствует дневная агрегация более чем из одной записи с подтверждённым суммированием до расчёта сверхурочных.",
      "expect": [
        {
          "match": {
            "event": "APP.DAYAGGREGATED",
            "detail.validRecordCount": {"gt": 1},
            "detail.sumBeforeOvertime": true,
            "detail.formulaVerified": true
          },
          "min": 1
        }
      ]
    },
    {
      "id": "C7",
      "text": "Когда суммарные часы за день превышают норму, сверхурочные учитываются как превышение.",
      "check": "test",
      "why_check": "В логе есть дневная агрегация с положительным превышением нормы и положительными сверхурочными, рассчитанными по проверенной формуле.",
      "expect": [
        {
          "match": {
            "event": "APP.DAYAGGREGATED",
            "detail.overNormHours": {"gt": 0},
            "detail.overtime": {"gt": 0},
            "detail.formulaVerified": true
          },
          "min": 1
        }
      ]
    },
    {
      "id": "C8",
      "text": "Недоработка в один день не уменьшает сверхурочные другого дня; итог складывается только из положительных дневных сверхурочных.",
      "check": "test",
      "why_check": "Лог содержит день с недоработкой и нулевыми сверхурочными, а также сверку человека, подтверждающую отсутствие междневного вычитания недостающих часов.",
      "expect": [
        {
          "match": {
            "event": "APP.DAYAGGREGATED",
            "detail.underNormHours": {"gt": 0},
            "detail.overtime": 0
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.OVERTIMECHECK",
            "detail.hasUnderworkDay": true,
            "detail.hasOvertimeDay": true,
            "detail.underworkNetted": false,
            "detail.dailyPositiveOnly": true,
            "detail.overtimeReconciled": true,
            "detail.overtime": {"gte": 0}
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.OVERTIMECHECK",
            "detail.underworkNetted": true
          }
        },
        {
          "none": {
            "event": "APP.OVERTIMECHECK",
            "detail.dailyPositiveOnly": false
          }
        },
        {
          "none": {
            "event": "APP.OVERTIMECHECK",
            "detail.overtimeReconciled": false
          }
        }
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C9",
      "text": "Рабочим днём считается только день с хотя бы одной верной записью, и пара человек-день учитывается один раз.",
      "check": "test",
      "why_check": "События рабочих дней содержат положительное число верных записей, признак допустимого источника и признак однократного учёта; пустые или неверные рабочие дни запрещены.",
      "expect": [
        {
          "match": {
            "event": "APP.DAYWORKED",
            "detail.validRecordCount": {"gte": 1},
            "detail.fromValidOnly": true,
            "detail.distinctPersonDay": true,
            "detail.countedOnce": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.DAYWORKED",
            "detail.validRecordCount": 0
          }
        },
        {
          "none": {
            "event": "APP.DAYWORKED",
            "detail.fromValidOnly": false
          }
        },
        {
          "none": {
            "event": "APP.DAYWORKED",
            "detail.countedOnce": false
          }
        }
      ]
    },
    {
      "id": "C10",
      "text": "Число дней человека равно числу разных рабочих дней по верным записям; несколько записей за тот же день не увеличивают счётчик.",
      "check": "test",
      "why_check": "Сводка человека содержит сверенное число уникальных дней и подтверждение обработки нескольких записей за один день без двойного счёта; противоречащие признаки запрещены.",
      "expect": [
        {
          "match": {
            "event": "APP.PERSONSUMMARY",
            "detail.days": {"gt": 0},
            "detail.daysReconciled": true,
            "detail.daysDistinctValidOnly": true,
            "detail.daysMethod": "UNIQUE_VALID_PERSON_DAY",
            "detail.hadMultipleRecordsSameDay": true,
            "detail.duplicateDayDoubleCounted": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PERSONSUMMARY",
            "detail.daysReconciled": false
          }
        },
        {
          "none": {
            "event": "APP.PERSONSUMMARY",
            "detail.daysDistinctValidOnly": false
          }
        },
        {
          "none": {
            "event": "APP.PERSONSUMMARY",
            "detail.duplicateDayDoubleCounted": true
          }
        },
        {
          "none": {
            "event": "APP.PERSONSUMMARY",
            "detail.daysMethod": {"ne": "UNIQUE_VALID_PERSON_DAY"}
          }
        }
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C11",
      "text": "Человек без единой верной записи исключается из people, часов и дней.",
      "check": "test",
      "why_check": "Лог содержит явное исключение человека с нулём верных записей и запрещает для такого случая ложные признаки включения или сводку с нулём записей.",
      "expect": [
        {
          "match": {
            "event": "APP.EXCLUDED",
            "detail.reason": "NO_VALID_RECORDS",
            "detail.validRecordCount": 0,
            "detail.inPeople": false,
            "detail.inHours": false,
            "detail.inDays": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.EXCLUDED",
            "detail.validRecordCount": 0,
            "detail.inPeople": true
          }
        },
        {
          "none": {
            "event": "APP.PERSONSUMMARY",
            "detail.validRecordCount": 0
          }
        }
      ]
    },
    {
      "id": "C12",
      "text": "В итоговом people остаются только люди, у которых есть хотя бы одна верная запись.",
      "check": "test",
      "why_check": "Итоговое событие подтверждает фильтрацию, а наличие сводок только с положительным числом верных записей и отсутствие противоречащих признаков доказывают результат.",
      "expect": [
        {
          "match": {
            "event": "APP.PEOPLERESULT",
            "detail.onlyPeopleWithValidRecords": true,
            "detail.zeroValidPeopleExcluded": true
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.PERSONSUMMARY",
            "detail.inPeople": true,
            "detail.validRecordCount": {"gte": 1}
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PEOPLERESULT",
            "detail.onlyPeopleWithValidRecords": false
          }
        },
        {
          "none": {
            "event": "APP.PEOPLERESULT",
            "detail.zeroValidPeopleExcluded": false
          }
        },
        {
          "none": {
            "event": "APP.PEOPLERESULT",
            "detail.zeroValidIncluded": true
          }
        }
      ]
    }
  ]
}
>>>

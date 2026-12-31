<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 759, "completion_tokens": 12603, "total_tokens": 13362, "prompt_tokens_details": {"cached_tokens": 256}, "completion_tokens_details": {"reasoning_tokens": 9446}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.01527604, "allowance": 0.00916562, "tokens": {"input": 503, "output": 12603, "reasoning": 9446, "cache_read": 256, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C-0001-1",
      "text": "Каждая запись, у которой конец не позже начала, признаётся ошибочной, попадает в bad, не учитывается в часах и не считается допустимой записью.",
      "check": "test",
      "why_check": "APP.RECORD_REJECTED фиксирует ошибочную запись с её индексом, признаком попадания в bad и признаком исключения из расчёта. APP.CHECK_RESULT с кодом INVALID_RECORD_EXCLUDED подтверждает, что все такие записи были сопоставлены с bad и исключены из подсчётов; отсутствие событий с обратными признаками и ненулевых нарушений доказывает выполнение.",
      "expect": [
        {
          "match": {
            "event": "APP.CHECK_RESULT",
            "detail.check": "INVALID_RECORD_EXCLUDED",
            "detail.ok": true,
            "detail.violations": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.CHECK_RESULT",
            "detail.check": "INVALID_RECORD_EXCLUDED",
            "detail.ok": false
          }
        },
        {
          "none": {
            "event": "APP.CHECK_RESULT",
            "detail.check": "INVALID_RECORD_EXCLUDED",
            "detail.violations": {"gt": 0}
          }
        },
        {
          "none": {
            "event": "APP.RECORD_REJECTED",
            "detail.reason": "end_le_start",
            "detail.in_bad": false
          }
        },
        {
          "none": {
            "event": "APP.RECORD_REJECTED",
            "detail.reason": "end_le_start",
            "detail.counted": true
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
      "id": "C-0001-2",
      "text": "Номера ошибочных записей в bad расположены по возрастанию.",
      "check": "test",
      "why_check": "APP.BAD_FINAL записывается после формирования итогового bad и содержит вычисленный признак sorted. Проверка BAD_INDICES_SORTED подтверждает сортировку; запрет sorted=false исключает неотсортированный итог.",
      "expect": [
        {
          "match": {
            "event": "APP.BAD_FINAL",
            "detail.sorted": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.BAD_FINAL",
            "detail.sorted": false
          }
        },
        {
          "match": {
            "event": "APP.CHECK_RESULT",
            "detail.check": "BAD_INDICES_SORTED",
            "detail.ok": true,
            "detail.violations": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.CHECK_RESULT",
            "detail.check": "BAD_INDICES_SORTED",
            "detail.ok": false
          }
        },
        {
          "none": {
            "event": "APP.CHECK_RESULT",
            "detail.check": "BAD_INDICES_SORTED",
            "detail.violations": {"gt": 0}
          }
        }
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C-0002-1",
      "text": "hours человека равны сумме длительностей всех его верных записей.",
      "check": "test",
      "why_check": "APP.RECORD_ACCEPTED фиксирует длительность каждой верной записи, APP.PERSON_SUMMARY — итоговые часы человека, а APP.HOURS_AUDIT — результат сравнения суммы верных записей с итогом. APP.CHECK_RESULT с кодом HOURS_SUM_VALID_RECORDS подтверждает отсутствие расхождений; события с equal=false или неполным включением запрещены.",
      "expect": [
        {
          "match": {
            "event": "APP.CHECK_RESULT",
            "detail.check": "HOURS_SUM_VALID_RECORDS",
            "detail.ok": true,
            "detail.violations": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.CHECK_RESULT",
            "detail.check": "HOURS_SUM_VALID_RECORDS",
            "detail.ok": false
          }
        },
        {
          "none": {
            "event": "APP.CHECK_RESULT",
            "detail.check": "HOURS_SUM_VALID_RECORDS",
            "detail.violations": {"gt": 0}
          }
        },
        {
          "none": {
            "event": "APP.HOURS_AUDIT",
            "detail.equal": false
          }
        },
        {
          "none": {
            "event": "APP.HOURS_AUDIT",
            "detail.included_all_valid_records": false
          }
        },
        {
          "none": {
            "event": "APP.RECORD_ACCEPTED",
            "detail.counted": false
          }
        },
        {
          "none": {
            "event": "APP.PERSON_SUMMARY",
            "detail.hours": {"lt": 0}
          }
        }
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C-0003-1",
      "text": "Переработка за день равна max(0, сумма часов всех верных записей этого человека за день минус norm).",
      "check": "test",
      "why_check": "APP.DAY_SUMMARY фиксирует итог по паре who/day и переработку только после сложения всех записей дня; APP.OVERTIME_AUDIT содержит сравнение фактической переработки с правилом. APP.CHECK_RESULT с кодом DAILY_OVERTIME_RULE подтверждает, что все дни рассчитаны именно по этому правилу, а запреты исключают отрицательную переработку и расчёт не из дневной суммы.",
      "expect": [
        {
          "match": {
            "event": "APP.CHECK_RESULT",
            "detail.check": "DAILY_OVERTIME_RULE",
            "detail.ok": true,
            "detail.violations": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.CHECK_RESULT",
            "detail.check": "DAILY_OVERTIME_RULE",
            "detail.ok": false
          }
        },
        {
          "none": {
            "event": "APP.CHECK_RESULT",
            "detail.check": "DAILY_OVERTIME_RULE",
            "detail.violations": {"gt": 0}
          }
        },
        {
          "none": {
            "event": "APP.DAY_SUMMARY",
            "detail.overtime": {"lt": 0}
          }
        },
        {
          "none": {
            "event": "APP.OVERTIME_AUDIT",
            "detail.equal": false
          }
        },
        {
          "none": {
            "event": "APP.OVERTIME_AUDIT",
            "detail.basis": {"ne": "sum_valid_records_for_who_day"}
          }
        }
      ]
    },
    {
      "id": "C-0003-2",
      "text": "Недоработка в один день не уменьшает переработку в другой день, а итоговая overtime человека равна сумме дневных переработок.",
      "check": "test",
      "why_check": "APP.OVERTIME_AUDIT показывает, что расчёт каждого дня использует только записи этого дня. APP.PERSON_OVERTIME_AUDIT сравнивает итоговую overtime человека с суммой дневных overtime. APP.CHECK_RESULT с кодом OVERTIME_NOT_OFFSET_ACROSS_DAYS подтверждает отсутствие междневного уменьшения.",
      "expect": [
        {
          "match": {
            "event": "APP.CHECK_RESULT",
            "detail.check": "OVERTIME_NOT_OFFSET_ACROSS_DAYS",
            "detail.ok": true,
            "detail.violations": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.CHECK_RESULT",
            "detail.check": "OVERTIME_NOT_OFFSET_ACROSS_DAYS",
            "detail.ok": false
          }
        },
        {
          "none": {
            "event": "APP.CHECK_RESULT",
            "detail.check": "OVERTIME_NOT_OFFSET_ACROSS_DAYS",
            "detail.violations": {"gt": 0}
          }
        },
        {
          "none": {
            "event": "APP.OVERTIME_AUDIT",
            "detail.used_other_day": true
          }
        },
        {
          "none": {
            "event": "APP.PERSON_OVERTIME_AUDIT",
            "detail.equal_to_sum_day_overtime": false
          }
        },
        {
          "none": {
            "event": "APP.PERSON_SUMMARY",
            "detail.overtime": {"lt": 0}
          }
        }
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C-0004-1",
      "text": "days равно количеству разных дней, в которые у человека была хотя бы одна верная запись.",
      "check": "test",
      "why_check": "APP.DAY_SUMMARY создаётся по уникальной паре who/day, а APP.DAYS_AUDIT сравнивает число таких уникальных пар с итоговым days в APP.PERSON_SUMMARY. APP.CHECK_RESULT с кодом DISTINCT_WORK_DAYS_COUNTED подтверждает совпадение; запрещено учитывать дубликаты дней или оставлять days меньше единицы у включённого человека.",
      "expect": [
        {
          "match": {
            "event": "APP.CHECK_RESULT",
            "detail.check": "DISTINCT_WORK_DAYS_COUNTED",
            "detail.ok": true,
            "detail.violations": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.CHECK_RESULT",
            "detail.check": "DISTINCT_WORK_DAYS_COUNTED",
            "detail.ok": false
          }
        },
        {
          "none": {
            "event": "APP.CHECK_RESULT",
            "detail.check": "DISTINCT_WORK_DAYS_COUNTED",
            "detail.violations": {"gt": 0}
          }
        },
        {
          "none": {
            "event": "APP.DAYS_AUDIT",
            "detail.equal": false
          }
        },
        {
          "none": {
            "event": "APP.DAYS_AUDIT",
            "detail.duplicate_days_counted": true
          }
        },
        {
          "none": {
            "event": "APP.PERSON_SUMMARY",
            "detail.days": {"lte": 0}
          }
        }
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C-0005-1",
      "text": "Человек, у которого нет ни одной верной записи, отсутствует в people.",
      "check": "test",
      "why_check": "APP.PERSON_SUMMARY создаётся только для людей с верными записями, APP.PEOPLE_FINAL фиксирует отсутствие людей без верных записей и успешность проверки, а APP.CHECK_RESULT с кодом EMPTY_PEOPLE_EXCLUDED подтверждает, что кандидаты без верных записей были исключены. Запрещены итоговые люди с valid_records<=0, days<=0 или итоговый список с такими людьми.",
      "expect": [
        {
          "match": {
            "event": "APP.CHECK_RESULT",
            "detail.check": "EMPTY_PEOPLE_EXCLUDED",
            "detail.ok": true,
            "detail.violations": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.CHECK_RESULT",
            "detail.check": "EMPTY_PEOPLE_EXCLUDED",
            "detail.ok": false
          }
        },
        {
          "none": {
            "event": "APP.CHECK_RESULT",
            "detail.check": "EMPTY_PEOPLE_EXCLUDED",
            "detail.violations": {"gt": 0}
          }
        },
        {
          "none": {
            "event": "APP.PERSON_SUMMARY",
            "detail.valid_records": {"lte": 0}
          }
        },
        {
          "none": {
            "event": "APP.PERSON_SUMMARY",
            "detail.days": {"lte": 0}
          }
        },
        {
          "match": {
            "event": "APP.PEOPLE_FINAL",
            "detail.all_people_have_valid_records": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PEOPLE_FINAL",
            "detail.contains_person_without_valid_records": true
          }
        },
        {
          "none": {
            "event": "APP.PEOPLE_FINAL",
            "detail.all_people_have_valid_records": false
          }
        }
      ]
    }
  ]
}
>>>

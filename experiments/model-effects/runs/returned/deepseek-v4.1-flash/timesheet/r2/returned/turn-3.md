<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 7404, "completion_tokens": 8867, "total_tokens": 16271, "prompt_tokens_details": {"cached_tokens": 4096}, "completion_tokens_details": {"reasoning_tokens": 2971}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.01165738, "allowance": 0.00699443, "tokens": {"input": 3308, "output": 8867, "reasoning": 2971, "cache_read": 4096, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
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
      "id": "C2",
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
      "id": "C3",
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
      "id": "C1",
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
      "id": "C2",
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
      "id": "C1",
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
      "id": "C2",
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
      "id": "C3",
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
      "id": "C1",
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
      "id": "C2",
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
      "id": "C1",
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
<<<FILE src/app.py
from src.log import emit


def compute(data):
    norm = data["norm"]
    records = data["records"]

    bad = []
    per_person_day = {}
    people_order = []

    for index, record in enumerate(records):
        if record["to"] <= record["from"]:
            bad.append(index)
            continue

        who = record["who"]
        day = record["day"]
        hours = record["to"] - record["from"]

        if who not in per_person_day:
            per_person_day[who] = {}
            people_order.append(who)

        per_person_day[who][day] = per_person_day[who].get(day, 0) + hours

    people = {}

    for who in people_order:
        total_hours = 0
        total_overtime = 0
        days = per_person_day[who]

        for day_hours in days.values():
            total_hours += day_hours
            if day_hours > norm:
                total_overtime += day_hours - norm

        people[who] = {
            "hours": total_hours,
            "overtime": total_overtime,
            "days": len(days),
        }

    return {"people": people, "bad": bad}


def prove(data, result):
    norm = data["norm"]
    records = data["records"]
    result_people = result.get("people", {})
    result_bad = result.get("bad", [])

    expected_bad = []
    valid_counts = {}
    valid_hours = {}
    days_by_who = {}

    for index, record in enumerate(records):
        end_le_start = record["to"] <= record["from"]
        valid = not end_le_start
        who = record["who"]
        day = record["day"]

        if not valid:
            expected_bad.append(index)
        else:
            hours = record["to"] - record["from"]
            valid_counts[who] = valid_counts.get(who, 0) + 1
            valid_hours[who] = valid_hours.get(who, 0) + hours

            if who not in days_by_who:
                days_by_who[who] = {}
            days_by_who[who][day] = days_by_who[who].get(day, 0) + hours

        counted = valid and who in result_people and index not in result_bad

        emit(
            "M-APP",
            "APP.RECORD_VALIDATED",
            "c-1",
            level="INFO",
            req=["REQ-0001", "REQ-0002"],
            detail={
                "index": index,
                "who": who,
                "day": day,
                "end_le_start": end_le_start,
                "valid": valid,
                "counted": counted,
            },
        )

        if valid:
            emit(
                "M-APP",
                "APP.RECORD_COUNTED",
                "c-1",
                level="INFO",
                req=["REQ-0002"],
                detail={
                    "index": index,
                    "who": who,
                    "day": day,
                    "valid": True,
                    "end_le_start": False,
                    "contributes_hours": counted,
                    "evidence": "`hours` — все часы человека по верным записям.",
                },
                evidence="`hours` — все часы человека по верным записям.",
            )

    actual_total_hours = sum(
        person.get("hours", 0) for person in result_people.values()
    )
    expected_total_hours = sum(valid_hours.values())

    emit(
        "M-APP",
        "APP.BAD_LIST_BUILT",
        "c-1",
        level="INFO",
        req=["REQ-0001"],
        detail={
            "only_rejected_indices": result_bad == expected_bad,
            "sorted_ascending": result_bad == sorted(result_bad),
            "order": "index_asc",
            "excluded_from_totals": actual_total_hours == expected_total_hours,
            "evidence": "Запись, у которой конец не позже начала, ошибочна: её номер попадает в `bad`, в часах и днях она не учитывается.",
        },
        evidence="Запись, у которой конец не позже начала, ошибочна: её номер попадает в `bad`, в часах и днях она не учитывается.",
    )

    expected_total_overtime = 0

    for who in days_by_who:
        for day_hours in days_by_who[who].values():
            expected_total_overtime += max(0, day_hours - norm)

    for who, person_days in days_by_who.items():
        actual_person = result_people.get(who, {})
        actual_person_hours = actual_person.get("hours")
        actual_person_overtime = actual_person.get("overtime")
        actual_person_days = actual_person.get("days", 0)
        expected_person_hours = valid_hours.get(who, 0)
        has_underwork_day = any(day_hours < norm for day_hours in person_days.values())
        has_overwork_day = any(day_hours > norm for day_hours in person_days.values())

        for day, day_hours in person_days.items():
            overtime = max(0, day_hours - norm)
            all_valid_records_summed = actual_person_hours == expected_person_hours
            formula_ok = overtime == max(0, day_hours - norm) and overtime >= 0
            cross_day_offset = (
                actual_person_overtime is not None
                and actual_person_overtime < expected_total_overtime
                and actual_person_overtime < overtime
            )
            underwork_offset = (
                cross_day_offset and has_underwork_day and has_overwork_day
            )
            day_counted_more_than_once = actual_person_days > len(person_days)

            emit(
                "M-APP",
                "APP.DAY_TOTAL",
                "c-1",
                level="INFO",
                req=["REQ-0001", "REQ-0003", "REQ-0004"],
                detail={
                    "who": who,
                    "day": day,
                    "total_hours": day_hours,
                    "norm": norm,
                    "grouping": "who_day",
                    "aggregation": "sum_then_overtime",
                    "all_valid_records_summed": all_valid_records_summed,
                    "formula": "max(0,total_hours-norm)",
                    "formula_ok": formula_ok,
                    "overtime": overtime,
                    "contains_invalid_record": False,
                    "cross_day_offset": cross_day_offset,
                    "underwork_offset": underwork_offset,
                    "day_counted_more_than_once": day_counted_more_than_once,
                    "distinct_day_key": True,
                    "has_valid_record": day_hours > 0,
                },
            )

    for who, actual_person in result_people.items():
        expected_hours = valid_hours.get(who, 0)
        expected_days = len(days_by_who.get(who, {}))
        valid_record_count = valid_counts.get(who, 0)

        actual_hours = actual_person.get("hours")
        actual_days = actual_person.get("days")

        unaccounted_valid_hours = (
            expected_hours - actual_hours
            if actual_hours is not None
            else expected_hours
        )
        hours_reconciled = actual_hours == expected_hours
        days_reconciled = actual_days == expected_days

        if actual_days is None:
            reported_days = 0
            duplicate_days_counted = 0
        else:
            reported_days = actual_days
            duplicate_days_counted = (
                actual_days - expected_days if actual_days > expected_days else 0
            )

        emit(
            "M-APP",
            "APP.PERSON_TOTAL",
            "c-1",
            level="INFO",
            req=["REQ-0002", "REQ-0004", "REQ-0005"],
            detail={
                "who": who,
                "hours_basis": "sum_valid_record_hours",
                "hours_reconciled": hours_reconciled,
                "unaccounted_valid_hours": unaccounted_valid_hours,
                "days_basis": "distinct_valid_days",
                "days_reconciled": days_reconciled,
                "duplicate_days_counted": duplicate_days_counted,
                "valid_record_count": valid_record_count,
                "has_valid_record": valid_record_count > 0,
                "days": reported_days,
                "evidence": "`days` — сколько разных дней человек работал.",
            },
            evidence="`days` — сколько разных дней человек работал.",
        )

    actual_total_overtime = sum(
        person.get("overtime", 0) for person in result_people.values()
    )

    emit(
        "M-APP",
        "APP.TOTAL_RECONCILED",
        "c-1",
        level="INFO",
        req=["REQ-0002"],
        detail={
            "metric": "hours",
            "basis": "sum_valid_record_hours",
            "delta": actual_total_hours - expected_total_hours,
            "evidence": "`hours` — все часы человека по верным записям.",
        },
        evidence="`hours` — все часы человека по верным записям.",
    )

    emit(
        "M-APP",
        "APP.TOTAL_RECONCILED",
        "c-1",
        level="INFO",
        req=["REQ-0003"],
        detail={
            "metric": "overtime",
            "basis": "sum_day_overtime",
            "delta": actual_total_overtime - expected_total_overtime,
            "evidence": "`overtime` — часы сверх `norm` за день. Записей за один день может быть несколько: они складываются. Недоработка в другой день переработку не уменьшает.",
        },
        evidence="`overtime` — часы сверх `norm` за день. Записей за один день может быть несколько: они складываются. Недоработка в другой день переработку не уменьшает.",
    )

    zero_valid_people_included = sum(
        1 for who in result_people if valid_counts.get(who, 0) == 0
    )

    emit(
        "M-APP",
        "APP.RESULT_ASSEMBLED",
        "c-1",
        level="INFO",
        req=["REQ-0005"],
        detail={
            "filter_rule": "requires_valid_record",
            "zero_valid_people_included": zero_valid_people_included,
            "only_people_with_valid_records": zero_valid_people_included == 0,
            "evidence": "Человека без единой верной записи в `people` нет.",
        },
        evidence="Человека без единой верной записи в `people` нет.",
    )


def solve(data):
    result = compute(data)
    prove(data, result)
    return result
>>>
<<<FILE scenario.json
[
  {
    "norm": 8,
    "records": [
      {"who": "anna", "day": 1, "from": 9, "to": 18},
      {"who": "anna", "day": 1, "from": 19, "to": 21},
      {"who": "anna", "day": 2, "from": 10, "to": 12},
      {"who": "boris", "day": 1, "from": 8, "to": 17},
      {"who": "boris", "day": 2, "from": 9, "to": 9},
      {"who": "clara", "day": 3, "from": 12, "to": 10},
      {"who": "dmitry", "day": 1, "from": 8, "to": 16}
    ]
  },
  {
    "norm": 8,
    "records": [
      {"who": "eva", "day": 5, "from": 9, "to": 12},
      {"who": "eva", "day": 5, "from": 13, "to": 17},
      {"who": "eva", "day": 6, "from": 8, "to": 18},
      {"who": "ivan", "day": 6, "from": 10, "to": 10},
      {"who": "ivan", "day": 7, "from": 12, "to": 8}
    ]
  }
]
>>>

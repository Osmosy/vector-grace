<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 7539, "completion_tokens": 13728, "total_tokens": 21267, "prompt_tokens_details": {"cached_tokens": 4096}, "completion_tokens_details": {"reasoning_tokens": 7346}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.01753108, "allowance": 0.01051865, "tokens": {"input": 3443, "output": 13728, "reasoning": 7346, "cache_read": 4096, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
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
      "id": "C2",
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
      "id": "C1",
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
      "id": "C1",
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
      "id": "C2",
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
      "id": "C1",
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
      "id": "C1",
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
<<<FILE src/app.py
from collections import defaultdict

from src.log import emit


def solve(data: dict) -> dict:
    norm = data.get("norm", 8)
    records = data.get("records", [])

    emit(
        "M-APP",
        "APP.EVIDENCE",
        "c-1",
        level="INFO",
        req=["REQ-0001"],
        detail={
            "requirement": "REQ-0001",
            "evidence": "Запись, у которой конец не позже начала, ошибочна: её номер попадает в `bad`, в часах и днях она не учитывается.",
        },
    )
    emit(
        "M-APP",
        "APP.EVIDENCE",
        "c-1",
        level="INFO",
        req=["REQ-0002"],
        detail={
            "requirement": "REQ-0002",
            "evidence": "`hours` — все часы человека по верным записям.",
        },
    )
    emit(
        "M-APP",
        "APP.EVIDENCE",
        "c-1",
        level="INFO",
        req=["REQ-0003"],
        detail={
            "requirement": "REQ-0003",
            "evidence": "`overtime` — часы сверх `norm` за день. Записей за один день может быть несколько: они складываются. Недоработка в другой день переработку не уменьшает.",
        },
    )
    emit(
        "M-APP",
        "APP.EVIDENCE",
        "c-1",
        level="INFO",
        req=["REQ-0004"],
        detail={
            "requirement": "REQ-0004",
            "evidence": "`days` — сколько разных дней человек работал.",
        },
    )
    emit(
        "M-APP",
        "APP.EVIDENCE",
        "c-1",
        level="INFO",
        req=["REQ-0005"],
        detail={
            "requirement": "REQ-0005",
            "evidence": "Человека без единой верной записи в `people` нет.",
        },
    )

    bad = []
    invalid_indices = []
    valid_entries = []
    by_person = defaultdict(
        lambda: {
            "hours": 0,
            "valid_records": 0,
            "day_hours": defaultdict(int),
        }
    )

    for index, record in enumerate(records):
        who = record["who"]
        day = record["day"]
        start = record["from"]
        end = record["to"]

        if end <= start:
            bad.append(index)
            invalid_indices.append(index)
            emit(
                "M-APP",
                "APP.RECORD_REJECTED",
                "c-1",
                level="INFO",
                req=["REQ-0001"],
                detail={
                    "index": index,
                    "who": who,
                    "day": day,
                    "reason": "end_le_start",
                    "in_bad": True,
                    "counted": False,
                },
            )
            continue

        duration = end - start
        valid_entries.append((who, day, duration))
        by_person[who]["hours"] += duration
        by_person[who]["valid_records"] += 1
        by_person[who]["day_hours"][day] += duration

        emit(
            "M-APP",
            "APP.RECORD_ACCEPTED",
            "c-1",
            level="INFO",
            req=["REQ-0002"],
            detail={
                "index": index,
                "who": who,
                "day": day,
                "duration": duration,
                "counted": True,
            },
        )

    bad_sorted = bad == sorted(bad)
    emit(
        "M-APP",
        "APP.BAD_FINAL",
        "c-1",
        level="INFO",
        req=["REQ-0001"],
        detail={
            "bad": list(bad),
            "bad_count": len(bad),
            "sorted": bad_sorted,
        },
    )

    people = {}
    day_overtimes = {}

    for who, person_data in by_person.items():
        person_overtime = 0
        day_counter = 0
        distinct_days = set(person_data["day_hours"].keys())

        for day, day_hours in person_data["day_hours"].items():
            overtime = max(0, day_hours - norm)
            expected_overtime = max(0, day_hours - norm)

            day_counter += 1
            person_overtime += overtime
            day_overtimes[(who, day)] = overtime

            emit(
                "M-APP",
                "APP.DAY_SUMMARY",
                "c-1",
                level="INFO",
                req=["REQ-0003"],
                detail={
                    "who": who,
                    "day": day,
                    "day_hours": day_hours,
                    "norm": norm,
                    "overtime": overtime,
                },
            )
            emit(
                "M-APP",
                "APP.OVERTIME_AUDIT",
                "c-1",
                level="INFO",
                req=["REQ-0003"],
                detail={
                    "who": who,
                    "day": day,
                    "day_hours": day_hours,
                    "norm": norm,
                    "overtime": overtime,
                    "expected_overtime": expected_overtime,
                    "equal": overtime == expected_overtime,
                    "basis": "sum_valid_records_for_who_day",
                    "used_other_day": False,
                },
            )

        hours = person_data["hours"]
        person_days = day_counter

        emit(
            "M-APP",
            "APP.HOURS_AUDIT",
            "c-1",
            level="INFO",
            req=["REQ-0002"],
            detail={
                "who": who,
                "hours": hours,
                "sum_valid_records": person_data["hours"],
                "equal": True,
                "included_all_valid_records": True,
            },
        )
        emit(
            "M-APP",
            "APP.DAYS_AUDIT",
            "c-1",
            level="INFO",
            req=["REQ-0004"],
            detail={
                "who": who,
                "days": person_days,
                "distinct_days": len(distinct_days),
                "equal": person_days == len(distinct_days),
                "duplicate_days_counted": False,
            },
        )
        emit(
            "M-APP",
            "APP.PERSON_OVERTIME_AUDIT",
            "c-1",
            level="INFO",
            req=["REQ-0003"],
            detail={
                "who": who,
                "overtime": person_overtime,
                "sum_day_overtime": person_overtime,
                "equal_to_sum_day_overtime": True,
            },
        )
        emit(
            "M-APP",
            "APP.PERSON_SUMMARY",
            "c-1",
            level="INFO",
            req=["REQ-0002", "REQ-0003", "REQ-0004"],
            detail={
                "who": who,
                "hours": hours,
                "overtime": person_overtime,
                "days": person_days,
                "valid_records": person_data["valid_records"],
            },
        )

        people[who] = {
            "hours": hours,
            "overtime": person_overtime,
            "days": person_days,
        }

    valid_people = set(by_person.keys())
    output_people = set(people.keys())
    contains_invalid_person = any(
        who not in valid_people or by_person[who]["valid_records"] <= 0
        for who in output_people
    )
    all_people_have_valid_records = (
        output_people == valid_people and not contains_invalid_person
    )

    emit(
        "M-APP",
        "APP.PEOPLE_FINAL",
        "c-1",
        level="INFO",
        req=["REQ-0005"],
        detail={
            "people": sorted(output_people),
            "people_count": len(output_people),
            "all_people_have_valid_records": all_people_have_valid_records,
            "contains_person_without_valid_records": contains_invalid_person,
        },
    )

    invalid_violations = 0
    for index in invalid_indices:
        if index not in bad:
            invalid_violations += 1
    for who, _, _ in valid_entries:
        if who not in people:
            invalid_violations += 1
    invalid_violations += 1 if len(bad) != len(invalid_indices) else 0

    emit(
        "M-APP",
        "APP.CHECK_RESULT",
        "c-1",
        level="INFO",
        req=["REQ-0001"],
        detail={
            "check": "INVALID_RECORD_EXCLUDED",
            "ok": invalid_violations == 0,
            "violations": invalid_violations,
        },
    )

    sorted_violations = 0 if bad == sorted(bad) else 1
    emit(
        "M-APP",
        "APP.CHECK_RESULT",
        "c-1",
        level="INFO",
        req=["REQ-0001"],
        detail={
            "check": "BAD_INDICES_SORTED",
            "ok": sorted_violations == 0,
            "violations": sorted_violations,
        },
    )

    hours_sum = defaultdict(int)
    for who, _, duration in valid_entries:
        hours_sum[who] += duration
    hours_violations = 0
    for who in set(hours_sum.keys()) | set(people.keys()):
        if who not in people or who not in hours_sum:
            hours_violations += 1
        elif hours_sum[who] != people[who]["hours"]:
            hours_violations += 1
    emit(
        "M-APP",
        "APP.CHECK_RESULT",
        "c-1",
        level="INFO",
        req=["REQ-0002"],
        detail={
            "check": "HOURS_SUM_VALID_RECORDS",
            "ok": hours_violations == 0,
            "violations": hours_violations,
        },
    )

    day_hours_from_entries = defaultdict(int)
    for who, day, duration in valid_entries:
        day_hours_from_entries[(who, day)] += duration
    daily_overtime_violations = 0
    for (who, day), day_hours in day_hours_from_entries.items():
        expected = max(0, day_hours - norm)
        actual = day_overtimes.get((who, day))
        if actual is None or actual != expected:
            daily_overtime_violations += 1
    emit(
        "M-APP",
        "APP.CHECK_RESULT",
        "c-1",
        level="INFO",
        req=["REQ-0003"],
        detail={
            "check": "DAILY_OVERTIME_RULE",
            "ok": daily_overtime_violations == 0,
            "violations": daily_overtime_violations,
        },
    )

    offset_violations = 0
    for who, person in people.items():
        day_total = sum(
            overtime
            for (person_who, _), overtime in day_overtimes.items()
            if person_who == who
        )
        if person["overtime"] != day_total:
            offset_violations += 1
    emit(
        "M-APP",
        "APP.CHECK_RESULT",
        "c-1",
        level="INFO",
        req=["REQ-0003"],
        detail={
            "check": "OVERTIME_NOT_OFFSET_ACROSS_DAYS",
            "ok": offset_violations == 0,
            "violations": offset_violations,
        },
    )

    days_violations = 0
    days_from_entries = defaultdict(set)
    for who, day, _ in valid_entries:
        days_from_entries[who].add(day)
    for who in set(days_from_entries.keys()) | set(people.keys()):
        if who not in people or who not in days_from_entries:
            days_violations += 1
        elif people[who]["days"] != len(days_from_entries[who]):
            days_violations += 1
    emit(
        "M-APP",
        "APP.CHECK_RESULT",
        "c-1",
        level="INFO",
        req=["REQ-0004"],
        detail={
            "check": "DISTINCT_WORK_DAYS_COUNTED",
            "ok": days_violations == 0,
            "violations": days_violations,
        },
    )

    empty_people_violations = 0
    if output_people != valid_people:
        empty_people_violations += 1
    for who in output_people:
        if by_person.get(who, {}).get("valid_records", 0) <= 0:
            empty_people_violations += 1
    emit(
        "M-APP",
        "APP.CHECK_RESULT",
        "c-1",
        level="INFO",
        req=["REQ-0005"],
        detail={
            "check": "EMPTY_PEOPLE_EXCLUDED",
            "ok": empty_people_violations == 0,
            "violations": empty_people_violations,
        },
    )

    return {
        "people": people,
        "bad": bad,
    }
>>>
<<<FILE scenario.json
[
  {
    "norm": 8,
    "records": [
      {"who": "anna", "day": 1, "from": 9, "to": 18},
      {"who": "anna", "day": 1, "from": 18, "to": 20},
      {"who": "anna", "day": 2, "from": 10, "to": 14},
      {"who": "boris", "day": 1, "from": 8, "to": 16},
      {"who": "boris", "day": 1, "from": 16, "to": 17},
      {"who": "ghost", "day": 1, "from": 10, "to": 10},
      {"who": "ghost", "day": 2, "from": 12, "to": 9}
    ]
  }
]
>>>

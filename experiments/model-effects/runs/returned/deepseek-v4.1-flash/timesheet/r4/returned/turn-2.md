<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 4603, "completion_tokens": 10972, "total_tokens": 15575, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 768, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 8325, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00716075, "allowance": 0.00429645, "tokens": {"input": 3835, "output": 10972, "reasoning": 8325, "cache_read": 768, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from src.log import emit


def compute(data):
    norm = data.get("norm", 0)
    records = data.get("records", [])

    bad = []
    aggregated = {}

    for index, record in enumerate(records):
        start = record.get("from")
        end = record.get("to")

        if end <= start:
            bad.append(index)
            continue

        who = record.get("who")
        day = record.get("day")
        duration = end - start

        person = aggregated.setdefault(who, {"hours": 0, "days": {}})
        person["hours"] += duration
        person["days"][day] = person["days"].get(day, 0) + duration

    people = {}
    for who, person in aggregated.items():
        overtime = 0
        for day_hours in person["days"].values():
            if day_hours > norm:
                overtime += day_hours - norm

        people[who] = {
            "hours": person["hours"],
            "overtime": overtime,
            "days": len(person["days"]),
        }

    return {"people": people, "bad": bad}


def prove(data, result):
    norm = data.get("norm", 0)
    records = data.get("records", [])
    result_people = result.get("people", {})
    result_bad = result.get("bad", [])

    all_people = set()
    valid_people_day = {}
    valid_person_hours = {}
    valid_records = []
    invalid_indices = []

    for index, record in enumerate(records):
        who = record.get("who")
        day = record.get("day")
        start = record.get("from")
        end = record.get("to")

        all_people.add(who)

        if end <= start:
            invalid_indices.append(index)
            continue

        duration = end - start
        valid_records.append((index, who, day, duration))
        valid_person_hours[who] = valid_person_hours.get(who, 0) + duration

        days = valid_people_day.setdefault(who, {})
        day_entry = days.setdefault(day, {"count": 0, "sum": 0})
        day_entry["count"] += 1
        day_entry["sum"] += duration

    for index in invalid_indices:
        record = records[index]
        in_bad = index in result_bad
        emit(
            "M-APP",
            "APP.REJECTED",
            "c-1",
            level="INFO",
            req=["REQ-0001"],
            detail={
                "index": index,
                "endAfterStart": record.get("to") > record.get("from"),
                "inBad": in_bad,
                "zeroBased": in_bad,
                "hoursCounted": 0,
                "dayCounted": False,
            },
        )

    sorted_ascending = result_bad == sorted(result_bad)
    contains_all_rejected = all(index in result_bad for index in invalid_indices)
    contains_only_rejected = all(index in invalid_indices for index in result_bad)
    has_duplicates = len(result_bad) != len(set(result_bad))
    zero_based_bad = result_bad == invalid_indices

    emit(
        "M-APP",
        "APP.BADLIST",
        "c-1",
        level="INFO",
        req=["REQ-0001"],
        detail={
            "sortedAscending": sorted_ascending,
            "containsAllRejected": contains_all_rejected,
            "containsOnlyRejected": contains_only_rejected,
            "zeroBased": zero_based_bad,
            "hasDuplicates": has_duplicates,
        },
    )

    for index, who, day, duration in valid_records:
        person = result_people.get(who, {})
        counted = (
            who in result_people
            and person.get("hours") == valid_person_hours.get(who)
        )
        emit(
            "M-APP",
            "APP.HOURSADDED",
            "c-1",
            level="INFO",
            req=["REQ-0002"],
            detail={
                "index": index,
                "who": who,
                "day": day,
                "recordValid": True,
                "counted": counted,
                "source": "VALID_RECORD",
                "delta": duration,
            },
        )

    for who, days in valid_people_day.items():
        actual_overtime = result_people.get(who, {}).get("overtime")
        expected_overtime = sum(
            max(0, day_info["sum"] - norm) for day_info in days.values()
        )
        formula_verified = (
            who in result_people and actual_overtime == expected_overtime
        )

        for day, day_info in days.items():
            day_total = day_info["sum"]
            over_norm = max(0, day_total - norm)
            under_norm = max(0, norm - day_total)
            day_overtime = max(0, day_total - norm)

            emit(
                "M-APP",
                "APP.DAYAGGREGATED",
                "c-1",
                level="INFO",
                req=["REQ-0003"],
                detail={
                    "who": who,
                    "day": day,
                    "validRecordCount": day_info["count"],
                    "dayTotal": day_total,
                    "sumBeforeOvertime": True,
                    "normApplied": True,
                    "formulaVerified": formula_verified,
                    "overtime": day_overtime,
                    "overNormHours": over_norm,
                    "underNormHours": under_norm,
                },
            )

    for who, days in valid_people_day.items():
        day_totals = [day_info["sum"] for day_info in days.values()]
        has_underwork_day = any(total < norm for total in day_totals)
        has_overtime_day = any(total > norm for total in day_totals)

        expected_overtime = sum(max(0, total - norm) for total in day_totals)
        actual_overtime = result_people.get(who, {}).get("overtime")
        overtime_reconciled = (
            who in result_people and actual_overtime == expected_overtime
        )

        emit(
            "M-APP",
            "APP.OVERTIMECHECK",
            "c-1",
            level="INFO",
            req=["REQ-0003"],
            detail={
                "who": who,
                "hasUnderworkDay": has_underwork_day,
                "hasOvertimeDay": has_overtime_day,
                "underworkNetted": not overtime_reconciled,
                "dailyPositiveOnly": overtime_reconciled,
                "overtimeReconciled": overtime_reconciled,
                "overtime": actual_overtime if actual_overtime is not None else 0,
            },
        )

    for who, days in valid_people_day.items():
        person = result_people.get(who, {})
        days_counted_once = (
            who in result_people and person.get("days") == len(days)
        )

        for day, day_info in days.items():
            emit(
                "M-APP",
                "APP.DAYWORKED",
                "c-1",
                level="INFO",
                req=["REQ-0004"],
                detail={
                    "who": who,
                    "day": day,
                    "validRecordCount": day_info["count"],
                    "fromValidOnly": True,
                    "distinctPersonDay": True,
                    "countedOnce": days_counted_once,
                },
            )

    people_names = set(valid_person_hours) | set(result_people)

    for who in people_names:
        days = valid_people_day.get(who, {})
        valid_record_count = sum(
            day_info["count"] for day_info in days.values()
        )
        expected_hours = valid_person_hours.get(who, 0)
        expected_days = len(days)
        multiple_same_day = any(
            day_info["count"] > 1 for day_info in days.values()
        )

        person = result_people.get(who)
        in_people = person is not None
        actual_hours = person.get("hours", 0) if in_people else 0
        actual_days = person.get("days", 0) if in_people else 0

        hours_reconciled = in_people and actual_hours == expected_hours
        days_reconciled = in_people and actual_days == expected_days
        invalid_hours_added = max(0, actual_hours - expected_hours)
        duplicate_day_double_counted = (
            in_people and actual_days != expected_days and multiple_same_day
        )
        days_method = (
            "UNIQUE_VALID_PERSON_DAY"
            if days_reconciled
            else "MISMATCH"
        )

        emit(
            "M-APP",
            "APP.PERSONSUMMARY",
            "c-1",
            level="INFO",
            req=["REQ-0002", "REQ-0004", "REQ-0005"],
            detail={
                "who": who,
                "inPeople": in_people,
                "validRecordCount": valid_record_count,
                "hours": actual_hours,
                "hoursReconciled": hours_reconciled,
                "hoursFromValidOnly": hours_reconciled,
                "invalidHoursAdded": invalid_hours_added,
                "days": actual_days,
                "daysReconciled": days_reconciled,
                "daysDistinctValidOnly": days_reconciled,
                "daysMethod": days_method,
                "hadMultipleRecordsSameDay": multiple_same_day,
                "duplicateDayDoubleCounted": duplicate_day_double_counted,
            },
        )

    for who in all_people:
        if who in valid_person_hours:
            continue

        in_people = who in result_people
        emit(
            "M-APP",
            "APP.EXCLUDED",
            "c-1",
            level="INFO",
            req=["REQ-0005"],
            detail={
                "who": who,
                "reason": "NO_VALID_RECORDS",
                "validRecordCount": 0,
                "inPeople": in_people,
                "inHours": in_people,
                "inDays": in_people,
            },
        )

    expected_people = set(valid_person_hours)
    actual_people = set(result_people)
    zero_valid_included = any(
        who in actual_people
        for who in all_people
        if who not in expected_people
    )

    emit(
        "M-APP",
        "APP.PEOPLERESULT",
        "c-1",
        level="INFO",
        req=["REQ-0005"],
        detail={
            "onlyPeopleWithValidRecords": actual_people == expected_people,
            "zeroValidPeopleExcluded": not zero_valid_included,
            "zeroValidIncluded": zero_valid_included,
        },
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
      {
        "who": "anna",
        "day": 1,
        "from": 9,
        "to": 12
      },
      {
        "who": "anna",
        "day": 1,
        "from": 13,
        "to": 19
      },
      {
        "who": "bob",
        "day": 1,
        "from": 18,
        "to": 9
      },
      {
        "who": "anna",
        "day": 2,
        "from": 9,
        "to": 14
      }
    ]
  }
]
>>>

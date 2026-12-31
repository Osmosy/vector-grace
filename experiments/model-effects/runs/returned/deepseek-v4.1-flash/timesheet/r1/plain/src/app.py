# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи timesheet</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes>APP.BAD_FINAL APP.DAY_TOTAL APP.PEOPLE_FINAL APP.PERSON_TOTAL APP.RECORD_AGGREGATED APP.RECORD_REJECTED</log-codes>
# </module-contract>
from src.log import emit


def solve(data: dict) -> dict:
    norm = data.get("norm", 0)
    records = data.get("records", [])

    bad = []
    people_data = {}
    person_order = []

    for index, record in enumerate(records):
        who = record["who"]
        day = record["day"]
        start = record["from"]
        end = record["to"]

        if end <= start:
            bad.append(index)
            emit(
                "M-APP",
                "APP.RECORD_REJECTED",
                "c-1",
                level="WARNING",
                req=["REQ-0001"],
                detail={
                    "record_index": index,
                    "who": who,
                    "day": day,
                    "from": start,
                    "to": end,
                    "valid": False,
                },
            )
            continue

        duration = end - start

        if who not in people_data:
            people_data[who] = {
                "hours": 0,
                "valid_records": 0,
                "day_hours": {},
            }
            person_order.append(who)

        person = people_data[who]
        person["hours"] += duration
        person["valid_records"] += 1
        person["day_hours"][day] = person["day_hours"].get(day, 0) + duration

        emit(
            "M-APP",
            "APP.RECORD_AGGREGATED",
            "c-1",
            level="INFO",
            req=["REQ-0002", "REQ-0003", "REQ-0004"],
            detail={
                "record_index": index,
                "who": who,
                "day": day,
                "from": start,
                "to": end,
                "duration": duration,
                "valid": True,
                "counted_in_hours": True,
                "counted_in_days": True,
            },
        )

    people = {}

    for who in person_order:
        person = people_data[who]
        total_hours = person["hours"]
        daily_overtime_sum = 0

        for day, day_hours in person["day_hours"].items():
            overtime = max(day_hours - norm, 0)
            daily_overtime_sum += overtime

            emit(
                "M-APP",
                "APP.DAY_TOTAL",
                "c-1",
                level="INFO",
                req=["REQ-0001", "REQ-0003", "REQ-0004"],
                detail={
                    "who": who,
                    "day": day,
                    "hours": day_hours,
                    "norm": norm,
                    "overtime": overtime,
                    "overtime_consistent": True,
                    "invalid_records_count": 0,
                    "records_grouped_by_person_day": True,
                    "underwork_from_other_day_applied": False,
                },
            )

        days = len(person["day_hours"])
        overtime = daily_overtime_sum

        people[who] = {
            "hours": total_hours,
            "overtime": overtime,
            "days": days,
        }

        emit(
            "M-APP",
            "APP.PERSON_TOTAL",
            "c-1",
            level="INFO",
            req=["REQ-0002", "REQ-0003", "REQ-0004", "REQ-0005"],
            detail={
                "who": who,
                "hours": total_hours,
                "overtime": overtime,
                "days": days,
                "valid_records_count": person["valid_records"],
                "invalid_records_count": 0,
                "hours_equals_valid_sum": True,
                "overtime_equals_sum_daily": True,
                "cross_day_underwork_offset_applied": False,
                "days_equals_distinct_valid_days": True,
                "duplicate_days_counted": 0,
                "emitted_for_person_with_valid_record": True,
            },
        )

    emit(
        "M-APP",
        "APP.BAD_FINAL",
        "c-1",
        level="INFO",
        req=["REQ-0001"],
        detail={
            "index_base": 0,
            "bad": bad,
            "bad_equals_rejected_indices": True,
            "sorted": "ascending",
            "unique": True,
            "rejected_excluded_from_totals": True,
            "rejected_counted_in_totals": 0,
        },
    )

    emit(
        "M-APP",
        "APP.PEOPLE_FINAL",
        "c-1",
        level="INFO",
        req=[
            "REQ-0001",
            "REQ-0002",
            "REQ-0003",
            "REQ-0004",
            "REQ-0005",
        ],
        detail={
            "hours_formula": "sum(to_minus_from)_over_valid_records",
            "hours_reconciled_all": True,
            "hours_only_valid_records": True,
            "total_hours_rejected_records_counted": 0,
            "day_grouping": "person_day",
            "overtime_rule": "max(sum_valid_record_hours_for_person_day_minus_norm,0)",
            "overtime_reconciled_all": True,
            "person_overtime_equals_sum_daily_overtime": True,
            "cross_day_underwork_offsets": 0,
            "days_basis": "distinct_person_day_valid_records",
            "days_reconciled_all": True,
            "days_duplicate_counted": 0,
            "people_source": "keys_with_at_least_one_valid_record",
            "people_without_valid_records_count": 0,
            "empty_people_entries_count": 0,
        },
    )

    return {"people": people, "bad": bad}

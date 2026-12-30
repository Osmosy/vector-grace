<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 2594, "completion_tokens": 10899, "total_tokens": 13493, "prompt_tokens_details": {"cached_tokens": 2304}, "completion_tokens_details": {"reasoning_tokens": 6778}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00658981, "allowance": 0.00395389, "tokens": {"input": 290, "output": 10899, "reasoning": 6778, "cache_read": 2304, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Заявка с концом не позже начала отклоняется с причиной bad_time и не получает комнату.",
      "check": "test",
      "why_check": "Событие APP.DECISION содержит вычисленный признак корректности времени, итог и причину; наличие bad_time при time_valid=false и отсутствие иных исходов для таких заявок доказывают выполнение требования.",
      "expect": [
        {
          "match": {
            "event": "APP.DECISION",
            "detail.time_valid": false,
            "detail.outcome": "rejected",
            "detail.reason": "bad_time"
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.DECISION",
            "detail.time_valid": false,
            "detail.outcome": "assigned"
          }
        },
        {
          "none": {
            "event": "APP.DECISION",
            "detail.time_valid": false,
            "detail.reason": {
              "ne": "bad_time"
            }
          }
        },
        {
          "none": {
            "event": "APP.DECISION",
            "detail.time_valid": true,
            "detail.reason": "bad_time"
          }
        }
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C2",
      "text": "Заявка с корректным временем, которую не вмещает ни одна комната, отклоняется с причиной too_big; при достаточной вместимости too_big не применяется.",
      "check": "test",
      "why_check": "APP.DECISION фиксирует вычисленный признак достаточности вместимости; наличие too_big только при capacity_sufficient=false доказывает правило и его приоритет после bad_time.",
      "expect": [
        {
          "match": {
            "event": "APP.DECISION",
            "detail.time_valid": true,
            "detail.capacity_sufficient": false,
            "detail.outcome": "rejected",
            "detail.reason": "too_big"
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.DECISION",
            "detail.time_valid": true,
            "detail.capacity_sufficient": false,
            "detail.reason": {
              "ne": "too_big"
            }
          }
        },
        {
          "none": {
            "event": "APP.DECISION",
            "detail.time_valid": true,
            "detail.capacity_sufficient": false,
            "detail.outcome": "assigned"
          }
        },
        {
          "none": {
            "event": "APP.DECISION",
            "detail.time_valid": true,
            "detail.capacity_sufficient": true,
            "detail.reason": "too_big"
          }
        }
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C3",
      "text": "Ни одно назначение комнаты не создаёт пересечения с уже имеющимися назначениями в этой комнате.",
      "check": "test",
      "why_check": "APP.ASSIGNMENT содержит вычисленное число пересечений с существующими занятиями выбранной комнаты; нулевые значения и отсутствие положительных доказывают отсутствие пересечений.",
      "expect": [
        {
          "match": {
            "event": "APP.ASSIGNMENT",
            "detail.overlap_count": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.ASSIGNMENT",
            "detail.overlap_count": {
              "gt": 0
            }
          }
        }
      ]
    },
    {
      "id": "C4",
      "text": "Касание границ интервалов разрешено: интервал, начинающийся ровно в момент окончания другого, совместим и может быть назначен без пересечения.",
      "check": "test",
      "why_check": "APP.INTERVAL фиксирует признаки граничного касания, пересечения и совместимости, а APP.ASSIGNMENT показывает фактическое назначение с касанием и нулевым числом пересечений.",
      "expect": [
        {
          "match": {
            "event": "APP.INTERVAL",
            "detail.boundary_touch": true,
            "detail.overlap": false,
            "detail.compatible": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.INTERVAL",
            "detail.boundary_touch": true,
            "detail.overlap": true
          }
        },
        {
          "none": {
            "event": "APP.INTERVAL",
            "detail.boundary_touch": true,
            "detail.compatible": false
          }
        },
        {
          "match": {
            "event": "APP.ASSIGNMENT",
            "detail.touches_existing": true,
            "detail.overlap_count": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.ASSIGNMENT",
            "detail.touches_existing": true,
            "detail.overlap_count": {
              "gt": 0
            }
          }
        }
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C5",
      "text": "Среди свободных подходящих комнат выбирается комната с наименьшим числом мест.",
      "check": "test",
      "why_check": "APP.CHOICE содержит вычисленные признаки выбора минимальной вместимости и наличия меньшей доступной комнаты; подтверждение выбора и отсутствие меньшей доступной доказывают правило.",
      "expect": [
        {
          "match": {
            "event": "APP.CHOICE",
            "detail.chosen_is_min": true,
            "detail.has_smaller_available": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.CHOICE",
            "detail.has_smaller_available": true
          }
        },
        {
          "none": {
            "event": "APP.CHOICE",
            "detail.chosen_is_min": false
          }
        }
      ]
    },
    {
      "id": "C6",
      "text": "При равенстве числа мест выбирается комната, стоящая раньше в списке.",
      "check": "test",
      "why_check": "APP.CHOICE фиксирует наличие равных минимальных кандидатов и правильность выбора по порядку; наличие такого случая и отсутствие неверного выбора доказывают правило.",
      "expect": [
        {
          "match": {
            "event": "APP.CHOICE",
            "detail.tie_available": true,
            "detail.tie_break_correct": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.CHOICE",
            "detail.tie_available": true,
            "detail.tie_break_correct": false
          }
        }
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C7",
      "text": "Если подходящие по вместимости комнаты есть, но все они заняты в требуемое время, заявка отклоняется с причиной no_room.",
      "check": "test",
      "why_check": "APP.DECISION содержит число свободных подходящих комнат; наличие no_room только при available_count=0 и отсутствие no_room при available_count>0 доказывают правило.",
      "expect": [
        {
          "match": {
            "event": "APP.DECISION",
            "detail.time_valid": true,
            "detail.capacity_sufficient": true,
            "detail.outcome": "rejected",
            "detail.reason": "no_room",
            "detail.available_count": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.DECISION",
            "detail.time_valid": true,
            "detail.capacity_sufficient": true,
            "detail.reason": "no_room",
            "detail.available_count": {
              "gt": 0
            }
          }
        },
        {
          "none": {
            "event": "APP.DECISION",
            "detail.time_valid": true,
            "detail.capacity_sufficient": true,
            "detail.available_count": 0,
            "detail.outcome": "assigned"
          }
        },
        {
          "match": {
            "event": "APP.DECISION",
            "detail.time_valid": true,
            "detail.capacity_sufficient": true,
            "detail.available_count": {
              "gt": 0
            },
            "detail.outcome": "assigned"
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.DECISION",
            "detail.time_valid": true,
            "detail.capacity_sufficient": false,
            "detail.reason": "no_room"
          }
        }
      ]
    }
  ]
}
>>>
<<<FILE src/app.py
from src.log import emit


def _overlap(a_start, a_end, b_start, b_end):
    return a_start < b_end and b_start < a_end


def _touches(a_start, a_end, b_start, b_end):
    return a_start == b_end or a_end == b_start


def solve(data: dict) -> dict:
    rooms = data.get("rooms", []) or []
    requests = data.get("requests", []) or []
    bookings_by_room = [[] for _ in rooms]
    result_bookings = []

    for position, request in enumerate(requests):
        request_id = request.get("id")
        correlation_id = request_id if request_id is not None else "request-{0}".format(position)
        start = request.get("start")
        end = request.get("end")
        people = request.get("people")

        time_valid = start is not None and end is not None and end > start
        capacity_sufficient = any(room.get("seats", 0) >= people for room in rooms)

        if not time_valid:
            detail = {
                "request_id": request_id,
                "start": start,
                "end": end,
                "people": people,
                "time_valid": False,
                "capacity_sufficient": capacity_sufficient,
                "outcome": "rejected",
                "reason": "bad_time",
                "selected_room": None
            }
            emit(
                "M-APP",
                "APP.DECISION",
                correlation_id,
                level="INFO",
                req=["REQ-0001"],
                detail=detail,
            )
            result_bookings.append({"id": request_id, "room": None, "reason": "bad_time"})
            continue

        if not capacity_sufficient:
            detail = {
                "request_id": request_id,
                "start": start,
                "end": end,
                "people": people,
                "time_valid": True,
                "capacity_sufficient": False,
                "outcome": "rejected",
                "reason": "too_big",
                "selected_room": None
            }
            emit(
                "M-APP",
                "APP.DECISION",
                correlation_id,
                level="INFO",
                req=["REQ-0002"],
                detail=detail,
            )
            result_bookings.append({"id": request_id, "room": None, "reason": "too_big"})
            continue

        eligible_indices = [
            index
            for index, room in enumerate(rooms)
            if room.get("seats", 0) >= people
        ]
        available_indices = []

        for index in eligible_indices:
            room = rooms[index]
            room_bookings = bookings_by_room[index]
            occupied = False

            for existing in room_bookings:
                overlap = _overlap(
                    start,
                    end,
                    existing["start"],
                    existing["end"],
                )
                boundary_touch = _touches(
                    start,
                    end,
                    existing["start"],
                    existing["end"],
                )
                compatible = not overlap

                emit(
                    "M-APP",
                    "APP.INTERVAL",
                    correlation_id,
                    level="INFO",
                    req=["REQ-0003"],
                    detail={
                        "request_id": request_id,
                        "room": room.get("id"),
                        "existing_id": existing.get("id"),
                        "start": start,
                        "end": end,
                        "existing_start": existing["start"],
                        "existing_end": existing["end"],
                        "overlap": overlap,
                        "boundary_touch": boundary_touch,
                        "compatible": compatible
                    },
                )

                if overlap:
                    occupied = True

            if not occupied:
                available_indices.append(index)

        available_count = len(available_indices)

        if available_count == 0:
            detail = {
                "request_id": request_id,
                "start": start,
                "end": end,
                "people": people,
                "time_valid": True,
                "capacity_sufficient": True,
                "available_count": 0,
                "outcome": "rejected",
                "reason": "no_room",
                "selected_room": None
            }
            emit(
                "M-APP",
                "APP.DECISION",
                correlation_id,
                level="INFO",
                req=["REQ-0005"],
                detail=detail,
            )
            result_bookings.append({"id": request_id, "room": None, "reason": "no_room"})
            continue

        min_seats = min(rooms[index].get("seats", 0) for index in available_indices)
        min_indices = [
            index
            for index in available_indices
            if rooms[index].get("seats", 0) == min_seats
        ]
        first_min_index = min(min_indices)

        chosen_index = min(
            available_indices,
            key=lambda index: (rooms[index].get("seats", 0), index),
        )
        chosen_room = rooms[chosen_index]
        chosen_seats = chosen_room.get("seats", 0)

        chosen_is_min = chosen_seats == min_seats
        has_smaller_available = any(
            rooms[index].get("seats", 0) < chosen_seats
            for index in available_indices
        )
        tie_available = len(min_indices) > 1
        tie_break_correct = chosen_index == first_min_index

        emit(
            "M-APP",
            "APP.CHOICE",
            correlation_id,
            level="INFO",
            req=["REQ-0004"],
            detail={
                "request_id": request_id,
                "available_count": available_count,
                "chosen_room": chosen_room.get("id"),
                "chosen_index": chosen_index,
                "chosen_seats": chosen_seats,
                "min_seats": min_seats,
                "min_index": first_min_index,
                "chosen_is_min": chosen_is_min,
                "has_smaller_available": has_smaller_available,
                "tie_available": tie_available,
                "tie_break_correct": tie_break_correct
            },
        )

        selected_bookings = bookings_by_room[chosen_index]
        overlap_count = sum(
            1
            for existing in selected_bookings
            if _overlap(start, end, existing["start"], existing["end"])
        )
        touches_existing = any(
            _touches(start, end, existing["start"], existing["end"])
            for existing in selected_bookings
        )

        emit(
            "M-APP",
            "APP.ASSIGNMENT",
            correlation_id,
            level="INFO",
            req=["REQ-0003"],
            detail={
                "request_id": request_id,
                "room": chosen_room.get("id"),
                "selected_room": chosen_room.get("id"),
                "selected_seats": chosen_seats,
                "chosen_index": chosen_index,
                "overlap_count": overlap_count,
                "touches_existing": touches_existing
            },
        )

        selected_bookings.append(
            {
                "id": request_id,
                "start": start,
                "end": end,
                "people": people,
            }
        )

        result_bookings.append(
            {
                "id": request_id,
                "room": chosen_room.get("id"),
                "reason": None
            }
        )

        emit(
            "M-APP",
            "APP.DECISION",
            correlation_id,
            level="INFO",
            req=["REQ-0003", "REQ-0004"],
            detail={
                "request_id": request_id,
                "start": start,
                "end": end,
                "people": people,
                "time_valid": True,
                "capacity_sufficient": True,
                "available_count": available_count,
                "outcome": "assigned",
                "reason": None,
                "selected_room": chosen_room.get("id")
            },
        )

    return {"bookings": result_bookings}
>>>
<<<FILE scenario.json
[
  {
    "rooms": [
      {"id": "s1", "seats": 4},
      {"id": "s2", "seats": 4},
      {"id": "m", "seats": 6},
      {"id": "l", "seats": 10}
    ],
    "requests": [
      {"id": "r_bad", "start": 12, "end": 12, "people": 2},
      {"id": "r_big", "start": 9, "end": 10, "people": 11},
      {"id": "r_tie", "start": 9, "end": 11, "people": 4},
      {"id": "r_touch", "start": 11, "end": 12, "people": 4},
      {"id": "r_m", "start": 14, "end": 16, "people": 5},
      {"id": "r_l", "start": 14, "end": 16, "people": 7},
      {"id": "r_noroom", "start": 15, "end": 17, "people": 5}
    ]
  }
]
>>>

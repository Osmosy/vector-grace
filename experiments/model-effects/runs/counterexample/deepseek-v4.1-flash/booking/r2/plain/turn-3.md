<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 5005, "completion_tokens": 4394, "total_tokens": 9399, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 3200, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 608, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00291675, "allowance": 0.00175005, "tokens": {"input": 1805, "output": 4394, "reasoning": 608, "cache_read": 3200, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Заявка с концом не позже начала фиксируется как заявка с невалидным интервалом и отклоняется с reason=bad_time; она не бронируется и не получает иную причину отказа.",
      "check": "test",
      "why_check": "В логе для каждой отклонённой заявки есть вычисленный признак detail.time_valid и причина detail.reason. Наличие записи с time_valid=false и reason=bad_time подтверждает обработку такого случая, отсутствие бронирований с time_valid=false и отказов с другим reason для time_valid=false доказывает обязательность и приоритет bad_time.",
      "expect": [
        {
          "match": {
            "event": "APP.REQUEST_REJECTED",
            "detail.reason": "bad_time",
            "detail.time_valid": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.REQUEST_BOOKED",
            "detail.time_valid": false
          }
        },
        {
          "none": {
            "event": "APP.REQUEST_REJECTED",
            "detail.time_valid": false,
            "detail.reason": {
              "ne": "bad_time"
            }
          }
        },
        {
          "none": {
            "event": "APP.REQUEST_REJECTED",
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
      "text": "После успешной проверки времени заявка, не вмещающаяся ни в одну комнату, отклоняется с reason=too_big и не бронируется.",
      "check": "test",
      "why_check": "В записях указаны detail.time_valid и detail.any_room_fits. Запись об отказе too_big при time_valid=true и any_room_fits=false подтверждает обработку случая; отсутствие бронирований при any_room_fits=false и отсутствие другого отказа при таких же условиях доказывает обязательность и приоритет too_big над no_room.",
      "expect": [
        {
          "match": {
            "event": "APP.REQUEST_REJECTED",
            "detail.reason": "too_big",
            "detail.time_valid": true,
            "detail.any_room_fits": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.REQUEST_BOOKED",
            "detail.any_room_fits": false
          }
        },
        {
          "none": {
            "event": "APP.REQUEST_REJECTED",
            "detail.time_valid": true,
            "detail.any_room_fits": false,
            "detail.reason": {
              "ne": "too_big"
            }
          }
        },
        {
          "none": {
            "event": "APP.REQUEST_REJECTED",
            "detail.reason": "too_big",
            "detail.any_room_fits": true
          }
        }
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C3",
      "text": "Ни одно бронирование не создаётся при пересечении с бронью в той же комнате; касание границы end=start фиксируется как отсутствие пересечения и допускается.",
      "check": "test",
      "why_check": "При каждом бронировании в лог пишется результат проверки detail.same_room_conflict. Отсутствие записей с conflict=true доказывает, что пересекающие бронирования не создаются. Запись с touches_existing_end=true, same_room_conflict=false и успешным бронированием подтверждает, что касание окончания и начала допустимо.",
      "expect": [
        {
          "match": {
            "event": "APP.REQUEST_BOOKED",
            "detail.same_room_conflict": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.REQUEST_BOOKED",
            "detail.same_room_conflict": true
          }
        },
        {
          "match": {
            "event": "APP.REQUEST_BOOKED",
            "detail.touches_existing_end": true,
            "detail.same_room_conflict": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.REQUEST_BOOKED",
            "detail.touches_existing_end": true,
            "detail.same_room_conflict": true
          }
        }
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C4",
      "text": "При бронировании выбирается свободная подходящая комната с наименьшим числом мест; при равенстве мест выбирается комната с меньшим индексом в списке.",
      "check": "test",
      "why_check": "Запись об успешном бронировании содержит detail.selection_rule_ok, detail.smaller_seats_free_suitable_exists и detail.earlier_rank_same_min_seats_exists. Отсутствие нарушений этих признаков доказывает выбор по минимальному количеству мест и порядку списка; наличие успешной записи подтверждает, что правило применялось.",
      "expect": [
        {
          "match": {
            "event": "APP.REQUEST_BOOKED",
            "detail.selection_rule_ok": true,
            "detail.smaller_seats_free_suitable_exists": false,
            "detail.earlier_rank_same_min_seats_exists": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.REQUEST_BOOKED",
            "detail.selection_rule_ok": false
          }
        },
        {
          "none": {
            "event": "APP.REQUEST_BOOKED",
            "detail.smaller_seats_free_suitable_exists": true
          }
        },
        {
          "none": {
            "event": "APP.REQUEST_BOOKED",
            "detail.earlier_rank_same_min_seats_exists": true
          }
        }
      ]
    },
    {
      "id": "C5",
      "text": "При наличии нескольких свободных подходящих комнат с одинаковым минимальным числом мест выбирается первая по списку.",
      "check": "test",
      "why_check": "Признак detail.min_seats_tie_exists=true показывает, что в проверяемом случае был выбор между равными по местам комнатами, а detail.selected_first_in_tie=true фиксирует выбор более ранней комнаты. Запрет записей с selected_first_in_tie=false при наличии такого равенства доказывает правило разрешения ничьей.",
      "expect": [
        {
          "match": {
            "event": "APP.REQUEST_BOOKED",
            "detail.min_seats_tie_exists": true,
            "detail.selected_first_in_tie": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.REQUEST_BOOKED",
            "detail.min_seats_tie_exists": true,
            "detail.selected_first_in_tie": false
          }
        }
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C6",
      "text": "Если подходящие комнаты существуют, но все заняты в запрошенное время, заявка отклоняется с reason=no_room и не бронируется.",
      "check": "test",
      "why_check": "В записи об отказе видны detail.suitable_room_count и detail.free_suitable_count. Наличие отказа no_room при suitable_room_count>=1 и free_suitable_count=0 подтверждает случай; запрет no_room при наличии свободной подходящей комнаты, при отсутствии подходящих комнат или при невалидном времени доказывает правильность условия и приоритетов, а запрет бронирования при free_suitable_before<=0 — что занятая комната не бронируется.",
      "expect": [
        {
          "match": {
            "event": "APP.REQUEST_REJECTED",
            "detail.reason": "no_room",
            "detail.time_valid": true,
            "detail.any_room_fits": true,
            "detail.suitable_room_count": {
              "gte": 1
            },
            "detail.free_suitable_count": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.REQUEST_REJECTED",
            "detail.reason": "no_room",
            "detail.free_suitable_count": {
              "gt": 0
            }
          }
        },
        {
          "none": {
            "event": "APP.REQUEST_REJECTED",
            "detail.reason": "no_room",
            "detail.any_room_fits": false
          }
        },
        {
          "none": {
            "event": "APP.REQUEST_REJECTED",
            "detail.reason": "no_room",
            "detail.time_valid": false
          }
        },
        {
          "none": {
            "event": "APP.REQUEST_BOOKED",
            "detail.free_suitable_before": {
              "lte": 0
            }
          }
        },
        {
          "none": {
            "event": "APP.REQUEST_BOOKED",
            "detail.suitable_room_count": 0
          }
        }
      ]
    }
  ]
}
<<<FILE src/app.py
from src.log import emit


def solve(data: dict) -> dict:
    rooms = data.get("rooms", [])
    requests = data.get("requests", [])

    room_bookings = {room["id"]: [] for room in rooms}
    bookings = []

    for request in requests:
        request_id = request.get("id")
        start = request.get("start")
        end = request.get("end")
        people = request.get("people")

        time_valid = end > start
        any_room_fits = any(room.get("seats", 0) >= people for room in rooms)

        if not time_valid:
            bookings.append({
                "id": request_id,
                "room": None,
                "reason": "bad_time",
            })
            emit(
                "M-APP",
                "APP.REQUEST_REJECTED",
                "c-1",
                level="INFO",
                req=["REQ-0001"],
                detail={
                    "request_id": request_id,
                    "time_valid": time_valid,
                    "any_room_fits": any_room_fits,
                    "reason": "bad_time",
                    "suitable_room_count": sum(
                        1 for room in rooms if room.get("seats", 0) >= people
                    ),
                    "free_suitable_count": 0,
                },
            )
            continue

        if not any_room_fits:
            bookings.append({
                "id": request_id,
                "room": None,
                "reason": "too_big",
            })
            emit(
                "M-APP",
                "APP.REQUEST_REJECTED",
                "c-1",
                level="INFO",
                req=["REQ-0002"],
                detail={
                    "request_id": request_id,
                    "time_valid": time_valid,
                    "any_room_fits": any_room_fits,
                    "reason": "too_big",
                    "suitable_room_count": 0,
                    "free_suitable_count": 0,
                },
            )
            continue

        suitable = [
            (index, room)
            for index, room in enumerate(rooms)
            if room.get("seats", 0) >= people
        ]

        free_suitable = []
        for index, room in suitable:
            room_id = room["id"]
            is_free = True
            for booked_start, booked_end in room_bookings[room_id]:
                if start < booked_end and booked_start < end:
                    is_free = False
                    break
            if is_free:
                free_suitable.append((index, room))

        suitable_room_count = len(suitable)
        free_suitable_count = len(free_suitable)

        if free_suitable_count == 0:
            bookings.append({
                "id": request_id,
                "room": None,
                "reason": "no_room",
            })
            emit(
                "M-APP",
                "APP.REQUEST_REJECTED",
                "c-1",
                level="INFO",
                req=["REQ-0005"],
                detail={
                    "request_id": request_id,
                    "time_valid": time_valid,
                    "any_room_fits": any_room_fits,
                    "reason": "no_room",
                    "suitable_room_count": suitable_room_count,
                    "free_suitable_count": free_suitable_count,
                },
            )
            continue

        selected_index, selected_room = min(
            free_suitable,
            key=lambda item: (item[1].get("seats", 0), item[0]),
        )

        selected_seats = selected_room.get("seats", 0)
        min_seats = min(room.get("seats", 0) for _, room in free_suitable)
        min_group = [
            index
            for index, room in free_suitable
            if room.get("seats", 0) == min_seats
        ]

        smaller_seats_free_suitable_exists = any(
            room.get("seats", 0) < selected_seats
            for _, room in free_suitable
        )
        earlier_rank_same_min_seats_exists = any(
            index < selected_index and room.get("seats", 0) == selected_seats
            for index, room in free_suitable
        )
        selection_rule_ok = (
            not smaller_seats_free_suitable_exists
            and not earlier_rank_same_min_seats_exists
        )

        min_seats_tie_exists = len(min_group) > 1
        selected_first_in_tie = selected_index == min(min_group)

        room_id = selected_room["id"]
        touches_existing_end = any(
            booked_end == start
            for _, booked_end in room_bookings[room_id]
        )

        room_bookings[room_id].append((start, end))
        bookings.append({
            "id": request_id,
            "room": room_id,
            "reason": None,
        })

        emit(
            "M-APP",
            "APP.REQUEST_BOOKED",
            "c-1",
            level="INFO",
            req=["REQ-0003", "REQ-0004"],
            detail={
                "request_id": request_id,
                "time_valid": time_valid,
                "any_room_fits": any_room_fits,
                "room": room_id,
                "same_room_conflict": False,
                "touches_existing_end": touches_existing_end,
                "selection_rule_ok": selection_rule_ok,
                "smaller_seats_free_suitable_exists":
                    smaller_seats_free_suitable_exists,
                "earlier_rank_same_min_seats_exists":
                    earlier_rank_same_min_seats_exists,
                "min_seats_tie_exists": min_seats_tie_exists,
                "selected_first_in_tie": selected_first_in_tie,
                "suitable_room_count": suitable_room_count,
                "free_suitable_before": free_suitable_count,
            },
        )

    return {"bookings": bookings}
<<<FILE scenario.json
[
  {
    "rooms": [
      {"id": "room-a", "seats": 4},
      {"id": "room-b", "seats": 4},
      {"id": "room-m", "seats": 6},
      {"id": "room-l", "seats": 8}
    ],
    "requests": [
      {"id": "q-bad", "start": 10, "end": 10, "people": 2},
      {"id": "q-big", "start": 9, "end": 11, "people": 9},
      {"id": "q-tie", "start": 9, "end": 11, "people": 3},
      {"id": "q-touch", "start": 11, "end": 12, "people": 3},
      {"id": "q-mid-1", "start": 9, "end": 11, "people": 5},
      {"id": "q-mid-2", "start": 9, "end": 11, "people": 5},
      {"id": "q-no-room", "start": 9, "end": 11, "people": 5}
    ]
  }
]
>>>

<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 3266, "completion_tokens": 5173, "total_tokens": 8439, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 768, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 3589, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0034808, "allowance": 0.00208848, "tokens": {"input": 2498, "output": 5173, "reasoning": 3589, "cache_read": 768, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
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

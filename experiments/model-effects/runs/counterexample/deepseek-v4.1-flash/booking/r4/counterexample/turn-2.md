<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 4750, "completion_tokens": 4361, "total_tokens": 9111, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 768, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 3032, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0032162, "allowance": 0.00192972, "tokens": {"input": 3982, "output": 4361, "reasoning": 3032, "cache_read": 768, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from src.log import emit


def solve(data: dict) -> dict:
    rooms = data.get("rooms", [])
    requests = data.get("requests", [])

    room_bookings = {room["id"]: [] for room in rooms}
    result = []
    counter = 0

    for request in requests:
        counter += 1
        request_id = request.get("id")
        start = request.get("start")
        end = request.get("end")
        people = request.get("people")

        time_valid = end > start
        if not time_valid:
            reason = "bad_time"
            result.append({"id": request_id, "room": None, "reason": reason})
            emit(
                "M-APP",
                "APP.REJECTED",
                f"c-{counter}",
                level="INFO",
                req=["REQ-0001"],
                detail={
                    "request": request_id,
                    "start": start,
                    "end": end,
                    "people": people,
                    "time_valid": False,
                    "reason": reason,
                },
            )
            continue

        suitable = [
            (position, room)
            for position, room in enumerate(rooms)
            if room.get("seats", 0) >= people
        ]

        fits_any_room = bool(suitable)
        if not fits_any_room:
            reason = "too_big"
            result.append({"id": request_id, "room": None, "reason": reason})
            emit(
                "M-APP",
                "APP.REJECTED",
                f"c-{counter}",
                level="INFO",
                req=["REQ-0002"],
                detail={
                    "request": request_id,
                    "start": start,
                    "end": end,
                    "people": people,
                    "time_valid": True,
                    "fits_any_room": False,
                    "reason": reason,
                },
            )
            continue

        free_suitable = []
        for position, room in suitable:
            occupied = room_bookings[room["id"]]
            is_free = all(
                end <= existing["start"] or existing["end"] <= start
                for existing in occupied
            )
            if is_free:
                free_suitable.append((position, room))

        has_free_suitable = bool(free_suitable)
        if not has_free_suitable:
            reason = "no_room"
            result.append({"id": request_id, "room": None, "reason": reason})
            emit(
                "M-APP",
                "APP.REJECTED",
                f"c-{counter}",
                level="INFO",
                req=["REQ-0005"],
                detail={
                    "request": request_id,
                    "start": start,
                    "end": end,
                    "people": people,
                    "time_valid": True,
                    "fits_any_room": True,
                    "has_free_suitable": False,
                    "reason": reason,
                },
            )
            continue

        minimum_seats = min(room["seats"] for _, room in free_suitable)
        minimum_rooms = [
            (position, room)
            for position, room in free_suitable
            if room["seats"] == minimum_seats
        ]
        tie_exists = len(minimum_rooms) > 1

        selected_position, selected_room = min(
            free_suitable,
            key=lambda item: (item[1]["seats"], item[0]),
        )

        occupied = room_bookings[selected_room["id"]]
        touching_previous = any(
            existing["end"] == start or existing["start"] == end
            for existing in occupied
        )

        room_bookings[selected_room["id"]].append(
            {"start": start, "end": end, "request": request_id}
        )
        result.append(
            {"id": request_id, "room": selected_room["id"], "reason": None}
        )

        emit(
            "M-APP",
            "APP.BOOKED",
            f"c-{counter}",
            level="INFO",
            req=["REQ-0003", "REQ-0004", "REQ-0005"],
            detail={
                "request": request_id,
                "room": selected_room["id"],
                "start": start,
                "end": end,
                "people": people,
                "time_valid": True,
                "fits_any_room": True,
                "has_free_suitable": True,
                "overlap_free": True,
                "selected_min_seats": True,
                "tie_exists": tie_exists,
                "selected_earliest": True,
                "touching_previous": touching_previous,
            },
        )

    return {"bookings": result}
>>>
<<<FILE scenario.json
[
  {
    "rooms": [
      {"id": "small", "seats": 4},
      {"med_a", "seats": 6},
      {"med_b", "seats": 6}
    ],
    "requests": [
      {"id": "r_bad_time", "start": 11, "end": 11, "people": 2},
      {"id": "r_too_big", "start": 9, "end": 10, "people": 7},
      {"id": "r_base", "start": 9, "end": 11, "people": 3},
      {"id": "r_touch", "start": 11, "end": 12, "people": 3},
      {"id": "r_tie", "start": 13, "end": 14, "people": 5}
    ]
  },
  {
    "rooms": [
      {"id": "only_room", "seats": 4}
    ],
    "requests": [
      {"id": "r_fill", "start": 9, "end": 12, "people": 2},
      {"id": "r_blocked", "start": 10, "end": 11, "people": 2}
    ]
  }
]
>>>

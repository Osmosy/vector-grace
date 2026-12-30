<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 594, "completion_tokens": 715, "total_tokens": 1309, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 512, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 272, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00044284, "allowance": 0.0002657, "tokens": {"input": 82, "output": 715, "reasoning": 272, "cache_read": 512, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from typing import Any, Dict, List


def solve(data: dict) -> dict:
    rooms: List[Dict[str, Any]] = data.get("rooms", [])
    requests: List[Dict[str, Any]] = data.get("requests", [])

    schedules: Dict[Any, List[tuple[int, int]]] = {
        room["id"]: [] for room in rooms
    }
    bookings: List[Dict[str, Any]] = []

    for request in requests:
        request_id = request.get("id")
        start = request.get("start")
        end = request.get("end")
        people = request.get("people")

        if end <= start:
            bookings.append({
                "id": request_id,
                "room": None,
                "reason": "bad_time",
            })
            continue

        suitable_rooms = [
            (index, room)
            for index, room in enumerate(rooms)
            if room["seats"] >= people
        ]

        if not suitable_rooms:
            bookings.append({
                "id": request_id,
                "room": None,
                "reason": "too_big",
            })
            continue

        suitable_rooms.sort(key=lambda item: (item[1]["seats"], item[0]))

        chosen_room = None
        for _, room in suitable_rooms:
            room_id = room["id"]
            is_free = all(
                not (start < booked_end and booked_start < end)
                for booked_start, booked_end in schedules[room_id]
            )
            if is_free:
                chosen_room = room
                break

        if chosen_room is None:
            bookings.append({
                "id": request_id,
                "room": None,
                "reason": "no_room",
            })
            continue

        room_id = chosen_room["id"]
        schedules[room_id].append((start, end))
        bookings.append({
            "id": request_id,
            "room": room_id,
            "reason": None,
        })

    return {"bookings": bookings}
>>>

<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 594, "completion_tokens": 731, "total_tokens": 1325, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 384, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 304, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00047125, "allowance": 0.00028275, "tokens": {"input": 210, "output": 731, "reasoning": 304, "cache_read": 384, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from typing import Any


def solve(data: dict) -> dict:
    rooms = data.get("rooms", [])
    requests = data.get("requests", [])

    bookings_by_room: dict[Any, list[tuple[int, int]]] = {
        room["id"]: [] for room in rooms
    }
    bookings: list[dict] = []

    for request in requests:
        request_id = request["id"]
        start = request["start"]
        end = request["end"]
        people = request["people"]

        if end <= start:
            bookings.append({
                "id": request_id,
                "room": None,
                "reason": "bad_time",
            })
            continue

        suitable_rooms = [
            room for room in rooms if room["seats"] >= people
        ]

        if not suitable_rooms:
            bookings.append({
                "id": request_id,
                "room": None,
                "reason": "too_big",
            })
            continue

        free_rooms = []
        for room in suitable_rooms:
            room_id = room["id"]
            is_free = all(
                end <= booked_start or booked_end <= start
                for booked_start, booked_end in bookings_by_room[room_id]
            )
            if is_free:
                free_rooms.append(room)

        if not free_rooms:
            bookings.append({
                "id": request_id,
                "room": None,
                "reason": "no_room",
            })
            continue

        selected_room = min(
            enumerate(free_rooms),
            key=lambda item: (item[1]["seats"], item[0]),
        )[1]
        selected_room_id = selected_room["id"]

        bookings_by_room[selected_room_id].append((start, end))
        bookings.append({
            "id": request_id,
            "room": selected_room_id,
            "reason": None,
        })

    return {"bookings": bookings}
>>>

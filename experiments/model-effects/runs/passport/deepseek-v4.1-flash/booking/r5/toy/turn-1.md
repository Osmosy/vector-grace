<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 579, "completion_tokens": 675, "total_tokens": 1254, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 262}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00049185, "allowance": 0.00029511, "tokens": {"input": 579, "output": 675, "reasoning": 262, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from typing import Any


def solve(data: dict) -> dict:
    rooms = data.get("rooms", [])
    requests = data.get("requests", [])

    # room_id -> list of accepted intervals (start, end)
    occupied: dict[Any, list[tuple[int, int]]] = {
        room["id"]: [] for room in rooms
    }

    bookings = []

    for request in requests:
        request_id = request["id"]
        start = request["start"]
        end = request["end"]
        people = request["people"]

        if end <= start:
            bookings.append(
                {"id": request_id, "room": None, "reason": "bad_time"}
            )
            continue

        suitable_rooms = [
            room for room in rooms if room["seats"] >= people
        ]

        if not suitable_rooms:
            bookings.append(
                {"id": request_id, "room": None, "reason": "too_big"}
            )
            continue

        # Stable sort preserves the original room order when seats are equal.
        suitable_rooms = sorted(suitable_rooms, key=lambda room: room["seats"])

        chosen_room = None
        for room in suitable_rooms:
            intervals = occupied[room["id"]]
            is_free = all(
                end <= booked_start or booked_end <= start
                for booked_start, booked_end in intervals
            )
            if is_free:
                chosen_room = room
                break

        if chosen_room is None:
            bookings.append(
                {"id": request_id, "room": None, "reason": "no_room"}
            )
            continue

        occupied[chosen_room["id"]].append((start, end))
        bookings.append(
            {"id": request_id, "room": chosen_room["id"], "reason": None}
        )

    return {"bookings": bookings}
>>>

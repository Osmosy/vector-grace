<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 509, "completion_tokens": 1345, "total_tokens": 1854, "prompt_tokens_details": {"cached_tokens": 256}, "completion_tokens_details": {"reasoning_tokens": 827}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00084572, "allowance": 0.00050743, "tokens": {"input": 253, "output": 1345, "reasoning": 827, "cache_read": 256, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from typing import Any, Dict, List, Tuple


def solve(data: dict) -> dict:
    rooms = data.get("rooms", [])
    requests = data.get("requests", [])

    # Preserve input order for tie-breaking while allowing rooms with equal
    # capacity or even duplicate ids to be treated as separate entries.
    ordered_rooms: List[Tuple[int, int, int, Any]] = []
    schedules: List[List[Tuple[Any, Any]]] = []

    for index, room in enumerate(rooms):
        seats = room["seats"]
        ordered_rooms.append((seats, index, index, room["id"]))
        schedules.append([])

    # Sort by capacity, then by original position in the room list.
    ordered_rooms.sort(key=lambda item: (item[0], item[1]))

    bookings: List[Dict[str, Any]] = []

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
            (seats, room_index, room_id)
            for seats, _, room_index, room_id in ordered_rooms
            if seats >= people
        ]

        if not suitable_rooms:
            bookings.append({
                "id": request_id,
                "room": None,
                "reason": "too_big",
            })
            continue

        selected_index = None
        selected_room_id = None

        for _, room_index, room_id in suitable_rooms:
            has_conflict = any(
                start < booked_end and booked_start < end
                for booked_start, booked_end in schedules[room_index]
            )

            if not has_conflict:
                selected_index = room_index
                selected_room_id = room_id
                break

        if selected_index is None:
            bookings.append({
                "id": request_id,
                "room": None,
                "reason": "no_room",
            })
        else:
            schedules[selected_index].append((start, end))
            bookings.append({
                "id": request_id,
                "room": selected_room_id,
                "reason": None,
            })

    return {"bookings": bookings}
>>>

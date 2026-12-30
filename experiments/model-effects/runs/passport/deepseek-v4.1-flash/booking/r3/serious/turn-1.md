<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 594, "completion_tokens": 778, "total_tokens": 1372, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 339}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0005559, "allowance": 0.00033354, "tokens": {"input": 594, "output": 778, "reasoning": 339, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from typing import Any, Dict, List


def solve(data: Dict[str, Any]) -> Dict[str, Any]:
    rooms: List[Dict[str, Any]] = data.get("rooms", [])
    requests: List[Dict[str, Any]] = data.get("requests", [])

    occupied: Dict[int, List[tuple]] = {index: [] for index in range(len(rooms))}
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

        suitable = [
            (room["seats"], index, room)
            for index, room in enumerate(rooms)
            if room["seats"] >= people
        ]

        if not suitable:
            bookings.append({
                "id": request_id,
                "room": None,
                "reason": "too_big",
            })
            continue

        suitable.sort(key=lambda item: (item[0], item[1]))

        chosen_index = None
        chosen_room = None

        for _, index, room in suitable:
            is_free = True
            for booked_start, booked_end in occupied[index]:
                if start < booked_end and booked_start < end:
                    is_free = False
                    break

            if is_free:
                chosen_index = index
                chosen_room = room
                break

        if chosen_room is None:
            bookings.append({
                "id": request_id,
                "room": None,
                "reason": "no_room",
            })
        else:
            occupied[chosen_index].append((start, end))
            bookings.append({
                "id": request_id,
                "room": chosen_room["id"],
                "reason": None,
            })

    return {"bookings": bookings}
>>>

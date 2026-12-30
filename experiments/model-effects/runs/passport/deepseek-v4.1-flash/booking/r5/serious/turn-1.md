<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 594, "completion_tokens": 1077, "total_tokens": 1671, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 0, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 692, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0007353, "allowance": 0.00044118, "tokens": {"input": 594, "output": 1077, "reasoning": 692, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
def _overlaps(start_a: int, end_a: int, start_b: int, end_b: int) -> bool:
    return start_a < end_b and start_b < end_a


def solve(data: dict) -> dict:
    rooms = data["rooms"]
    requests = data["requests"]

    occupied = [[] for _ in rooms]
    bookings = []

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

        suitable = [
            index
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

        suitable.sort(key=lambda index: (rooms[index]["seats"], index))

        chosen = None
        for index in suitable:
            is_free = all(
                not _overlaps(start, end, busy_start, busy_end)
                for busy_start, busy_end in occupied[index]
            )
            if is_free:
                chosen = index
                break

        if chosen is None:
            bookings.append({
                "id": request_id,
                "room": None,
                "reason": "no_room",
            })
            continue

        occupied[chosen].append((start, end))
        bookings.append({
            "id": request_id,
            "room": rooms[chosen]["id"],
            "reason": None,
        })

    return {"bookings": bookings}
>>>

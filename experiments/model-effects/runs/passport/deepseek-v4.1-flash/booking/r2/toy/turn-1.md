<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 579, "completion_tokens": 777, "total_tokens": 1356, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 0, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 434, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00055305, "allowance": 0.00033183, "tokens": {"input": 579, "output": 777, "reasoning": 434, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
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

        free = []
        for index in suitable:
            has_overlap = any(
                start < booked_end and booked_start < end
                for booked_start, booked_end in occupied[index]
            )
            if not has_overlap:
                free.append(index)

        if not free:
            bookings.append({
                "id": request_id,
                "room": None,
                "reason": "no_room",
            })
            continue

        selected = min(
            free,
            key=lambda index: (rooms[index]["seats"], index),
        )

        occupied[selected].append((start, end))
        bookings.append({
            "id": request_id,
            "room": rooms[selected]["id"],
            "reason": None,
        })

    return {"bookings": bookings}
>>>

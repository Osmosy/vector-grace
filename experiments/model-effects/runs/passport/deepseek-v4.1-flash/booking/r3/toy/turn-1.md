<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 579, "completion_tokens": 710, "total_tokens": 1289, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 384, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 333, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0004564, "allowance": 0.00027384, "tokens": {"input": 195, "output": 710, "reasoning": 333, "cache_read": 384, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
def solve(data: dict) -> dict:
    rooms = data.get("rooms", [])
    requests = data.get("requests", [])

    bookings = []
    occupancy = {index: [] for index in range(len(rooms))}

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
            (index, room)
            for index, room in enumerate(rooms)
            if room.get("seats", 0) >= people
        ]

        if not suitable:
            bookings.append({
                "id": request_id,
                "room": None,
                "reason": "too_big",
            })
            continue

        available = []
        for index, room in suitable:
            is_free = all(
                end <= booked_start or booked_end <= start
                for booked_start, booked_end in occupancy[index]
            )
            if is_free:
                available.append((index, room))

        if not available:
            bookings.append({
                "id": request_id,
                "room": None,
                "reason": "no_room",
            })
            continue

        index, room = min(
            available,
            key=lambda item: (item[1].get("seats", 0), item[0]),
        )
        occupancy[index].append((start, end))

        bookings.append({
            "id": request_id,
            "room": room.get("id"),
            "reason": None,
        })

    return {"bookings": bookings}
>>>

<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 480, "completion_tokens": 636, "total_tokens": 1116, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 256, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 237, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00041597, "allowance": 0.00024958, "tokens": {"input": 224, "output": 636, "reasoning": 237, "cache_read": 256, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
def solve(data: dict) -> dict:
    rooms = data.get("rooms", [])
    requests = data.get("requests", [])

    schedules = {room["id"]: [] for room in rooms}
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

        capable_rooms = [
            (index, room)
            for index, room in enumerate(rooms)
            if room["seats"] >= people
        ]

        if not capable_rooms:
            bookings.append({
                "id": request_id,
                "room": None,
                "reason": "too_big",
            })
            continue

        available_rooms = []
        for index, room in capable_rooms:
            room_id = room["id"]
            is_free = all(
                not (start < booked_end and booked_start < end)
                for booked_start, booked_end in schedules[room_id]
            )
            if is_free:
                available_rooms.append((room["seats"], index, room))

        if not available_rooms:
            bookings.append({
                "id": request_id,
                "room": None,
                "reason": "no_room",
            })
            continue

        _, _, chosen_room = min(available_rooms, key=lambda item: (item[0], item[1]))
        room_id = chosen_room["id"]
        schedules[room_id].append((start, end))

        bookings.append({
            "id": request_id,
            "room": room_id,
            "reason": None,
        })

    return {"bookings": bookings}
>>>

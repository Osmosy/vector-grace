<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 579, "completion_tokens": 642, "total_tokens": 1221, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 256, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 252, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00043442, "allowance": 0.00026065, "tokens": {"input": 323, "output": 642, "reasoning": 252, "cache_read": 256, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
def solve(data: dict) -> dict:
    rooms = data.get("rooms", [])
    requests = data.get("requests", [])

    bookings = []
    room_bookings = {id(room): [] for room in rooms}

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

        suitable.sort(key=lambda item: (item[1].get("seats", 0), item[0]))

        selected_room = None
        for _, room in suitable:
            existing = room_bookings[id(room)]
            occupied = any(
                booking_start < end and start < booking_end
                for booking_start, booking_end in existing
            )
            if not occupied:
                selected_room = room
                break

        if selected_room is None:
            bookings.append({
                "id": request_id,
                "room": None,
                "reason": "no_room",
            })
            continue

        room_bookings[id(selected_room)].append((start, end))
        bookings.append({
            "id": request_id,
            "room": selected_room.get("id"),
            "reason": None,
        })

    return {"bookings": bookings}
>>>

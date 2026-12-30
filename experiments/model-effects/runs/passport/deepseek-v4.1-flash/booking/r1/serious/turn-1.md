<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 594, "completion_tokens": 820, "total_tokens": 1414, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 0, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 416, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0005811, "allowance": 0.00034866, "tokens": {"input": 594, "output": 820, "reasoning": 416, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
def solve(data: dict) -> dict:
    rooms = data.get("rooms", [])
    requests = data.get("requests", [])

    bookings = []
    occupied = [[] for _ in rooms]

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

        fitting_rooms = [
            (index, room)
            for index, room in enumerate(rooms)
            if room.get("seats", 0) >= people
        ]

        if not fitting_rooms:
            bookings.append({
                "id": request_id,
                "room": None,
                "reason": "too_big",
            })
            continue

        best_index = None
        best_room = None

        for index, room in fitting_rooms:
            is_free = all(
                not (start < booked_end and booked_start < end)
                for booked_start, booked_end in occupied[index]
            )

            if not is_free:
                continue

            if (
                best_room is None
                or room.get("seats", 0) < best_room.get("seats", 0)
            ):
                best_index = index
                best_room = room

        if best_room is None:
            bookings.append({
                "id": request_id,
                "room": None,
                "reason": "no_room",
            })
            continue

        occupied[best_index].append((start, end))
        bookings.append({
            "id": request_id,
            "room": best_room.get("id"),
            "reason": None,
        })

    return {"bookings": bookings}
>>>

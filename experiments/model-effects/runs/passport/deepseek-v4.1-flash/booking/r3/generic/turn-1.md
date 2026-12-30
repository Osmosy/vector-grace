<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 509, "completion_tokens": 2508, "total_tokens": 3017, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 384, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 1935, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0015247, "allowance": 0.00091482, "tokens": {"input": 125, "output": 2508, "reasoning": 1935, "cache_read": 384, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
def solve(data: dict) -> dict:
    rooms = data.get("rooms") or []
    requests = data.get("requests") or []

    room_entries = []
    for index, room in enumerate(rooms):
        if not isinstance(room, dict):
            continue
        seats = room.get("seats")
        if isinstance(seats, int) and not isinstance(seats, bool):
            room_entries.append((seats, index, room))

    room_entries.sort(key=lambda item: (item[0], item[1]))

    occupied = {}
    bookings = []

    for request in requests:
        request_id = request.get("id") if isinstance(request, dict) else None

        if not isinstance(request, dict):
            bookings.append({
                "id": request_id,
                "room": None,
                "reason": "bad_time",
            })
            continue

        start = request.get("start")
        end = request.get("end")

        valid_time = (
            isinstance(start, int)
            and not isinstance(start, bool)
            and isinstance(end, int)
            and not isinstance(end, bool)
            and end > start
        )

        if not valid_time:
            bookings.append({
                "id": request_id,
                "room": None,
                "reason": "bad_time",
            })
            continue

        people = request.get("people")
        valid_people = isinstance(people, int) and not isinstance(people, bool)

        suitable_rooms = (
            [
                (seats, index, room)
                for seats, index, room in room_entries
                if seats >= people
            ]
            if valid_people
            else []
        )

        if not suitable_rooms:
            bookings.append({
                "id": request_id,
                "room": None,
                "reason": "too_big",
            })
            continue

        chosen = None
        for seats, index, room in suitable_rooms:
            intervals = occupied.get(index, [])
            has_conflict = any(
                interval_start < end and start < interval_end
                for interval_start, interval_end in intervals
            )

            if not has_conflict:
                chosen = (index, room)
                break

        if chosen is None:
            bookings.append({
                "id": request_id,
                "room": None,
                "reason": "no_room",
            })
            continue

        room_index, room = chosen
        occupied.setdefault(room_index, []).append((start, end))
        bookings.append({
            "id": request_id,
            "room": room.get("id"),
            "reason": None,
        })

    return {"bookings": bookings}
>>>

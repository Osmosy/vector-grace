<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 480, "completion_tokens": 885, "total_tokens": 1365, "prompt_tokens_details": {"cached_tokens": 256}, "completion_tokens_details": {"reasoning_tokens": 508}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00056537, "allowance": 0.00033922, "tokens": {"input": 224, "output": 885, "reasoning": 508, "cache_read": 256, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
def solve(data: dict) -> dict:
    rooms = data.get("rooms", [])
    requests = data.get("requests", [])

    busy = [[] for _ in rooms]
    bookings = []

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
            index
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

        available_rooms = []
        for index in fitting_rooms:
            is_free = all(
                end <= occupied_start or start >= occupied_end
                for occupied_start, occupied_end in busy[index]
            )
            if is_free:
                available_rooms.append(index)

        if not available_rooms:
            bookings.append({
                "id": request_id,
                "room": None,
                "reason": "no_room",
            })
            continue

        selected_index = min(
            available_rooms,
            key=lambda index: (rooms[index].get("seats", 0), index),
        )

        busy[selected_index].append((start, end))
        bookings.append({
            "id": request_id,
            "room": rooms[selected_index].get("id"),
            "reason": None,
        })

    return {"bookings": bookings}
>>>

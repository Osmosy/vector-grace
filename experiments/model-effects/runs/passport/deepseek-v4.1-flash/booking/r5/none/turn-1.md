<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 480, "completion_tokens": 689, "total_tokens": 1169, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 289}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0004854, "allowance": 0.00029124, "tokens": {"input": 480, "output": 689, "reasoning": 289, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
def solve(data: dict) -> dict:
    rooms = data.get("rooms", [])
    requests = data.get("requests", [])

    occupied = {room["id"]: [] for room in rooms}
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
            (index, room)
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

        available = []
        for index, room in suitable:
            room_id = room["id"]
            has_conflict = any(
                existing_start < end and start < existing_end
                for existing_start, existing_end in occupied[room_id]
            )
            if not has_conflict:
                available.append((room["seats"], index, room))

        if not available:
            bookings.append({
                "id": request_id,
                "room": None,
                "reason": "no_room",
            })
            continue

        available.sort(key=lambda item: (item[0], item[1]))
        selected_room = available[0][2]
        selected_room_id = selected_room["id"]

        occupied[selected_room_id].append((start, end))
        bookings.append({
            "id": request_id,
            "room": selected_room_id,
            "reason": None,
        })

    return {"bookings": bookings}
>>>
<<<END>>>


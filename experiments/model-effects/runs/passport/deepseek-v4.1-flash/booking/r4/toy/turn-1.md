<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 579, "completion_tokens": 527, "total_tokens": 1106, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 188}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00040305, "allowance": 0.00024183, "tokens": {"input": 579, "output": 527, "reasoning": 188, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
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
            bookings.append({"id": request_id, "room": None, "reason": "bad_time"})
            continue

        suitable = [room for room in rooms if room["seats"] >= people]

        if not suitable:
            bookings.append({"id": request_id, "room": None, "reason": "too_big"})
            continue

        free = []
        for index, room in enumerate(suitable):
            occupied = schedules[room["id"]]
            is_free = all(
                end <= booked_start or booked_end <= start
                for booked_start, booked_end in occupied
            )
            if is_free:
                free.append((room["seats"], index, room))

        if not free:
            bookings.append({"id": request_id, "room": None, "reason": "no_room"})
            continue

        _, _, selected = min(free, key=lambda item: (item[0], item[1]))
        schedules[selected["id"]].append((start, end))
        bookings.append({"id": request_id, "room": selected["id"], "reason": None})

    return {"bookings": bookings}
>>>

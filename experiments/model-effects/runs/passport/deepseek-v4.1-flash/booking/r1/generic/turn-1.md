<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 509, "completion_tokens": 1365, "total_tokens": 1874, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 1016}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00089535, "allowance": 0.00053721, "tokens": {"input": 509, "output": 1365, "reasoning": 1016, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
def solve(data: dict) -> dict:
    rooms = data.get("rooms") or []
    requests = data.get("requests") or []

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

        chosen_index = None
        for index in suitable:
            is_free = all(
                end <= booked_start or booked_end <= start
                for booked_start, booked_end in occupied[index]
            )
            if is_free:
                chosen_index = index
                break

        if chosen_index is None:
            bookings.append({
                "id": request_id,
                "room": None,
                "reason": "no_room",
            })
            continue

        occupied[chosen_index].append((start, end))
        bookings.append({
            "id": request_id,
            "room": rooms[chosen_index]["id"],
            "reason": None,
        })

    return {"bookings": bookings}
>>>

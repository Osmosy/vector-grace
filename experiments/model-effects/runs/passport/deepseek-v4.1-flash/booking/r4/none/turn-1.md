<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 480, "completion_tokens": 709, "total_tokens": 1189, "prompt_tokens_details": {"cached_tokens": 256}, "completion_tokens_details": {"reasoning_tokens": 345}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00045977, "allowance": 0.00027586, "tokens": {"input": 224, "output": 709, "reasoning": 345, "cache_read": 256, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
def solve(data: dict) -> dict:
    rooms = data.get("rooms", [])
    requests = data.get("requests", [])

    occupied = [[] for _ in rooms]
    bookings = []

    for request in requests:
        request_id = request["id"]
        start = request["start"]
        end = request["end"]
        people = request["people"]

        if end <= start:
            bookings.append({"id": request_id, "room": None, "reason": "bad_time"})
            continue

        if not any(room["seats"] >= people for room in rooms):
            bookings.append({"id": request_id, "room": None, "reason": "too_big"})
            continue

        candidates = sorted(
            (
                (room["seats"], index, room)
                for index, room in enumerate(rooms)
                if room["seats"] >= people
            ),
            key=lambda item: (item[0], item[1]),
        )

        chosen_index = None
        for _, index, _ in candidates:
            is_free = all(
                end <= booked_start or booked_end <= start
                for booked_start, booked_end in occupied[index]
            )
            if is_free:
                chosen_index = index
                break

        if chosen_index is None:
            bookings.append({"id": request_id, "room": None, "reason": "no_room"})
            continue

        occupied[chosen_index].append((start, end))
        bookings.append(
            {
                "id": request_id,
                "room": rooms[chosen_index]["id"],
                "reason": None,
            }
        )

    return {"bookings": bookings}
>>>

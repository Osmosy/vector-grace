<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 480, "completion_tokens": 652, "total_tokens": 1132, "cached_tokens": 0, "prompt_cache_hit_tokens": 0, "prompt_cache_miss_tokens": 480, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 297}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0004632, "allowance": 0.00027792, "tokens": {"input": 480, "output": 652, "reasoning": 297, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
def solve(data: dict) -> dict:
    rooms = data.get("rooms", [])
    requests = data.get("requests", [])

    occupied = [[] for _ in rooms]
    room_order = sorted(
        range(len(rooms)),
        key=lambda i: (rooms[i]["seats"], i),
    )
    bookings = []

    for request in requests:
        start = request["start"]
        end = request["end"]
        people = request["people"]

        if end <= start:
            bookings.append({
                "id": request["id"],
                "room": None,
                "reason": "bad_time",
            })
            continue

        if not any(room["seats"] >= people for room in rooms):
            bookings.append({
                "id": request["id"],
                "room": None,
                "reason": "too_big",
            })
            continue

        chosen_index = None
        for index in room_order:
            if rooms[index]["seats"] < people:
                continue

            is_free = all(
                end <= busy_start or busy_end <= start
                for busy_start, busy_end in occupied[index]
            )
            if is_free:
                chosen_index = index
                break

        if chosen_index is None:
            bookings.append({
                "id": request["id"],
                "room": None,
                "reason": "no_room",
            })
            continue

        occupied[chosen_index].append((start, end))
        bookings.append({
            "id": request["id"],
            "room": rooms[chosen_index]["id"],
            "reason": None,
        })

    return {"bookings": bookings}
>>>

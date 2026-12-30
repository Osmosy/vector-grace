<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 462, "completion_tokens": 398, "total_tokens": 860, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0002683, "allowance": 0.0002683, "tokens": {"input": 462, "output": 398, "reasoning": 0, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
def solve(data: dict) -> dict:
    rooms = data.get("rooms") or []
    requests = data.get("requests") or []

    # Отсортированный по вместимости список комнат: (seats, index, id)
    sorted_rooms = sorted(
        [(r["seats"], i, r["id"]) for i, r in enumerate(rooms)],
        key=lambda x: (x[0], x[1]),
    )
    max_seats = max((r["seats"] for r in rooms), default=0)

    # Занятость: room_id -> список (start, end)
    busy = {r["id"]: [] for r in rooms}

    bookings = []
    for req in requests:
        start = req["start"]
        end = req["end"]
        people = req["people"]

        if end <= start:
            bookings.append({"id": req["id"], "room": None, "reason": "bad_time"})
            continue

        if people > max_seats:
            bookings.append({"id": req["id"], "room": None, "reason": "too_big"})
            continue

        chosen = None
        for seats, _idx, room_id in sorted_rooms:
            if seats < people:
                continue
            conflict = False
            for (bs, be) in busy[room_id]:
                if start < be and bs < end:
                    conflict = True
                    break
            if not conflict:
                chosen = room_id
                break

        if chosen is None:
            bookings.append({"id": req["id"], "room": None, "reason": "no_room"})
        else:
            busy[chosen].append((start, end))
            bookings.append({"id": req["id"], "room": chosen, "reason": None})

    return {"bookings": bookings}
>>>
```

<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 539, "completion_tokens": 383, "total_tokens": 922, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00027235, "allowance": 0.00027235, "tokens": {"input": 539, "output": 383, "reasoning": 0, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
def solve(data: dict) -> dict:
    rooms = data.get("rooms", [])
    requests = data.get("requests", [])

    # Занятость каждой комнаты: список интервалов (start, end)
    busy = {room["id"]: [] for room in rooms}

    bookings = []
    for req in requests:
        rid = req["id"]
        start = req["start"]
        end = req["end"]
        people = req["people"]

        # REQ-0001
        if end <= start:
            bookings.append({"id": rid, "room": None, "reason": "bad_time"})
            continue

        # REQ-0002
        fitting = [r for r in rooms if r["seats"] >= people]
        if not fitting:
            bookings.append({"id": rid, "room": None, "reason": "too_big"})
            continue

        # REQ-0004: сортировка по местам, затем по позиции в списке
        fitting.sort(key=lambda r: (r["seats"], rooms.index(r)))

        chosen = None
        for room in fitting:
            intervals = busy[room["id"]]
            # REQ-0003: пересечение, если start < e и s < end; встык разрешён
            if all(end <= s or start >= e for s, e in intervals):
                chosen = room
                break

        if chosen is None:
            # REQ-0005
            bookings.append({"id": rid, "room": None, "reason": "no_room"})
        else:
            busy[chosen["id"]].append((start, end))
            bookings.append({"id": rid, "room": chosen["id"], "reason": None})

    return {"bookings": bookings}
>>>
```

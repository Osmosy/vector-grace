<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 462, "completion_tokens": 319, "total_tokens": 781, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0002288, "allowance": 0.0002288, "tokens": {"input": 462, "output": 319, "reasoning": 0, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
def solve(data: dict) -> dict:
    rooms = data.get("rooms", [])
    requests = data.get("requests", [])

    bookings = []
    busy = {room["id"]: [] for room in rooms}

    for req in requests:
        start = req["start"]
        end = req["end"]
        people = req["people"]

        if end <= start:
            bookings.append({"id": req["id"], "room": None, "reason": "bad_time"})
            continue

        suitable = [r for r in rooms if r["seats"] >= people]
        if not suitable:
            bookings.append({"id": req["id"], "room": None, "reason": "too_big"})
            continue

        suitable.sort(key=lambda r: (r["seats"], rooms.index(r)))

        chosen = None
        for room in suitable:
            rid = room["id"]
            ok = True
            for (bs, be) in busy[rid]:
                if start < be and bs < end:
                    ok = False
                    break
            if ok:
                chosen = room
                break

        if chosen is None:
            bookings.append({"id": req["id"], "room": None, "reason": "no_room"})
        else:
            busy[chosen["id"]].append((start, end))
            bookings.append({"id": req["id"], "room": chosen["id"], "reason": None})

    return {"bookings": bookings}
>>>
```

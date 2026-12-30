<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 523, "completion_tokens": 309, "total_tokens": 832, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00023295, "allowance": 0.00023295, "tokens": {"input": 523, "output": 309, "reasoning": 0, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
def solve(data: dict) -> dict:
    rooms = data.get("rooms", [])
    bookings = []
    # room_id -> list of (start, end)
    busy = {r["id"]: [] for r in rooms}

    for req in data.get("requests", []):
        start, end, people = req["start"], req["end"], req["people"]
        if end <= start:
            bookings.append({"id": req["id"], "room": None, "reason": "bad_time"})
            continue

        fitting = [r for r in rooms if r["seats"] >= people]
        if not fitting:
            bookings.append({"id": req["id"], "room": None, "reason": "too_big"})
            continue

        fitting.sort(key=lambda r: (r["seats"], rooms.index(r)))
        chosen = None
        for r in fitting:
            overlaps = any(not (end <= s or start >= e) for s, e in busy[r["id"]])
            if not overlaps:
                chosen = r
                break

        if chosen is None:
            bookings.append({"id": req["id"], "room": None, "reason": "no_room"})
        else:
            busy[chosen["id"]].append((start, end))
            bookings.append({"id": req["id"], "room": chosen["id"], "reason": None})

    return {"bookings": bookings}
>>>
```

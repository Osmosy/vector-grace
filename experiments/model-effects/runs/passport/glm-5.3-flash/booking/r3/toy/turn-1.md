<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 523, "completion_tokens": 285, "total_tokens": 808, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00022095, "allowance": 0.00022095, "tokens": {"input": 523, "output": 285, "reasoning": 0, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
def solve(data: dict) -> dict:
    rooms = data.get("rooms", [])
    bookings = []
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
        free = [r for r in fitting
                if all(end <= s or start >= e for s, e in busy[r["id"]])]
        if not free:
            bookings.append({"id": req["id"], "room": None, "reason": "no_room"})
            continue
        free.sort(key=lambda r: (r["seats"], rooms.index(r)))
        room = free[0]
        busy[room["id"]].append((start, end))
        bookings.append({"id": req["id"], "room": room["id"], "reason": None})
    return {"bookings": bookings}
>>>
```

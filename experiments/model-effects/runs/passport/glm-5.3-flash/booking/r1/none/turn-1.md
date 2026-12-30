<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 434, "completion_tokens": 283, "total_tokens": 717, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0002066, "allowance": 0.0002066, "tokens": {"input": 434, "output": 283, "reasoning": 0, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
def solve(data: dict) -> dict:
    rooms = data.get("rooms", [])
    bookings = []
    busy = {r["id"]: [] for r in rooms}

    for req in data.get("requests", []):
        start, end, people = req["start"], req["end"], req["people"]
        reason = None
        if end <= start:
            reason = "bad_time"
        elif all(people > r["seats"] for r in rooms):
            reason = "too_big"

        if reason is None:
            candidates = [
                r for r in rooms
                if r["seats"] >= people and all(end <= s or e <= start for s, e in busy[r["id"]])
            ]
            if candidates:
                best = min(candidates, key=lambda r: (r["seats"], rooms.index(r)))
                busy[best["id"]].append((start, end))
                bookings.append({"id": req["id"], "room": best["id"], "reason": None})
            else:
                bookings.append({"id": req["id"], "room": None, "reason": "no_room"})
        else:
            bookings.append({"id": req["id"], "room": None, "reason": reason})

    return {"bookings": bookings}
>>>
```

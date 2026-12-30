<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 434, "completion_tokens": 310, "total_tokens": 744, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0002201, "allowance": 0.0002201, "tokens": {"input": 434, "output": 310, "reasoning": 0, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
def solve(data: dict) -> dict:
    rooms = data.get("rooms", [])
    bookings = []
    busy = {r["id"]: [] for r in rooms}

    def conflicts(room_id, start, end):
        return any(not (end <= s or start >= e) for s, e in busy[room_id])

    for req in data.get("requests", []):
        start, end, people = req["start"], req["end"], req["people"]
        if end <= start:
            bookings.append({"id": req["id"], "room": None, "reason": "bad_time"})
            continue
        candidates = [r for r in rooms if r["seats"] >= people]
        if not candidates:
            bookings.append({"id": req["id"], "room": None, "reason": "too_big"})
            continue
        candidates.sort(key=lambda r: (r["seats"], rooms.index(r)))
        chosen = None
        for r in candidates:
            if not conflicts(r["id"], start, end):
                chosen = r
                break
        if chosen is None:
            bookings.append({"id": req["id"], "room": None, "reason": "no_room"})
        else:
            busy[chosen["id"]].append((start, end))
            bookings.append({"id": req["id"], "room": chosen["id"], "reason": None})

    return {"bookings": bookings}
>>>

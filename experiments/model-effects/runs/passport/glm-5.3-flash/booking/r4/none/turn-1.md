<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 434, "completion_tokens": 261, "total_tokens": 695, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0001956, "allowance": 0.0001956, "tokens": {"input": 434, "output": 261, "reasoning": 0, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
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
        elif not any(r["seats"] >= people for r in rooms):
            reason = "too_big"

        chosen = None
        if reason is None:
            candidates = [r for r in rooms if r["seats"] >= people]
            candidates.sort(key=lambda r: (r["seats"], rooms.index(r)))
            for r in candidates:
                rid = r["id"]
                if all(end <= s or e <= start for s, e in busy[rid]):
                    chosen = rid
                    break
            if chosen is None:
                reason = "no_room"

        if chosen is not None:
            busy[chosen].append((start, end))
        bookings.append({"id": req["id"], "room": chosen, "reason": reason})

    return {"bookings": bookings}
>>>

<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 539, "completion_tokens": 308, "total_tokens": 847, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 5}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00023485, "allowance": 0.00023485, "tokens": {"input": 539, "output": 308, "reasoning": 5, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
def solve(data: dict) -> dict:
    rooms = data.get("rooms", [])
    bookings = []

    def conflicts(room_id, start, end):
        for b in bookings:
            if b["room"] != room_id:
                continue
            if b["start"] < end and start < b["end"]:
                return True
        return False

    for req in data.get("requests", []):
        rid = req["id"]
        start = req["start"]
        end = req["end"]
        people = req["people"]

        if end <= start:
            bookings.append({"id": rid, "room": None, "reason": "bad_time"})
            continue

        fitting = [r for r in rooms if r["seats"] >= people]
        if not fitting:
            bookings.append({"id": rid, "room": None, "reason": "too_big"})
            continue

        fitting.sort(key=lambda r: (r["seats"], rooms.index(r)))
        chosen = None
        for r in fitting:
            if not conflicts(r["id"], start, end):
                chosen = r
                break

        if chosen is None:
            bookings.append({"id": rid, "room": None, "reason": "no_room"})
        else:
            bookings.append({"id": rid, "room": chosen["id"], "reason": None})

    return {"bookings": bookings}
>>>


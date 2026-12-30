def solve(data: dict) -> dict:
    rooms = data.get("rooms", [])
    bookings = []
    occupied = {r["id"]: [] for r in rooms}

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
            if all(end <= s or e <= start for s, e in occupied[r["id"]]):
                chosen = r
                break
        if chosen is None:
            bookings.append({"id": req["id"], "room": None, "reason": "no_room"})
        else:
            occupied[chosen["id"]].append((start, end))
            bookings.append({"id": req["id"], "room": chosen["id"], "reason": None})

    return {"bookings": bookings}

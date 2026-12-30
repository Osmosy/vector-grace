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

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

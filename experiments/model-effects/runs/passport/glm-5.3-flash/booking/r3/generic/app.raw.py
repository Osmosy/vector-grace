def solve(data: dict) -> dict:
    rooms = data.get("rooms") or []
    requests = data.get("requests") or []

    # room id -> list of (start, end) booked intervals
    busy = {room["id"]: [] for room in rooms}

    bookings = []
    for req in requests:
        rid = req["id"]
        start = req["start"]
        end = req["end"]
        people = req["people"]

        if end <= start:
            bookings.append({"id": rid, "room": None, "reason": "bad_time"})
            continue

        candidates = [
            room for room in rooms
            if room["seats"] >= people
        ]
        if not candidates:
            bookings.append({"id": rid, "room": None, "reason": "too_big"})
            continue

        # REQ-0004: smallest seats, then earlier in list
        candidates.sort(key=lambda room: (room["seats"],))

        chosen = None
        for room in candidates:
            intervals = busy[room["id"]]
            if all(end <= s or e <= start for s, e in intervals):
                chosen = room
                break

        if chosen is None:
            bookings.append({"id": rid, "room": None, "reason": "no_room"})
        else:
            busy[chosen["id"]].append((start, end))
            bookings.append({"id": rid, "room": chosen["id"], "reason": None})

    return {"bookings": bookings}

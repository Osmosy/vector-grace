# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи booking</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes></log-codes>
# </module-contract>
def solve(data: dict) -> dict:
    rooms = data.get("rooms", [])
    bookings = []
    # room_id -> list of (start, end)
    busy = {r["id"]: [] for r in rooms}

    for req in data.get("requests", []):
        start = req["start"]
        end = req["end"]
        people = req["people"]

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
            rid = r["id"]
            if all(end <= s or start >= e for s, e in busy[rid]):
                chosen = r
                break

        if chosen is None:
            bookings.append({"id": req["id"], "room": None, "reason": "no_room"})
        else:
            busy[chosen["id"]].append((start, end))
            bookings.append({"id": req["id"], "room": chosen["id"], "reason": None})

    return {"bookings": bookings}

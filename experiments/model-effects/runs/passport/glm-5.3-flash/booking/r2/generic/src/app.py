# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи booking</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes></log-codes>
# </module-contract>
def solve(data: dict) -> dict:
    rooms = data.get("rooms", [])
    requests = data.get("requests", [])
    bookings = []

    for req in requests:
        rid = req.get("id")
        start = req.get("start")
        end = req.get("end")
        people = req.get("people", 0)

        if not isinstance(start, int) or not isinstance(end, int) or end <= start:
            bookings.append({"id": rid, "room": None, "reason": "bad_time"})
            continue

        suitable = [r for r in rooms if r.get("seats", 0) >= people]
        if not suitable:
            bookings.append({"id": rid, "room": None, "reason": "too_big"})
            continue

        # sort by seats, then original order
        order = {i: idx for idx, r in enumerate(rooms)}
        suitable.sort(key=lambda r: (r.get("seats", 0), order[id(r)]))

        placed = None
        for room in suitable:
            conflict = False
            for b in bookings:
                if b["room"] == room.get("id") and b["reason"] is None:
                    prev = next(x for x in requests if x.get("id") == b["id"])
                    if prev["start"] < end and start < prev["end"]:
                        conflict = True
                        break
            if not conflict:
                placed = room
                break

        if placed is None:
            bookings.append({"id": rid, "room": None, "reason": "no_room"})
        else:
            bookings.append({"id": rid, "room": placed.get("id"), "reason": None})

    return {"bookings": bookings}

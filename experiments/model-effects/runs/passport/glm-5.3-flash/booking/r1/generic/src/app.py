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
    busy = {room["id"]: [] for room in rooms}

    for req in requests:
        start = req["start"]
        end = req["end"]
        people = req["people"]

        if end <= start:
            bookings.append({"id": req["id"], "room": None, "reason": "bad_time"})
            continue

        suitable = [r for r in rooms if r["seats"] >= people]
        if not suitable:
            bookings.append({"id": req["id"], "room": None, "reason": "too_big"})
            continue

        suitable.sort(key=lambda r: (r["seats"], rooms.index(r)))

        chosen = None
        for room in suitable:
            rid = room["id"]
            ok = True
            for (bs, be) in busy[rid]:
                if start < be and bs < end:
                    ok = False
                    break
            if ok:
                chosen = room
                break

        if chosen is None:
            bookings.append({"id": req["id"], "room": None, "reason": "no_room"})
        else:
            busy[chosen["id"]].append((start, end))
            bookings.append({"id": req["id"], "room": chosen["id"], "reason": None})

    return {"bookings": bookings}

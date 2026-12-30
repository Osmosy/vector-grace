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
    # занятость: room_id -> список (start, end)
    busy = {r["id"]: [] for r in rooms}

    for req in data.get("requests", []):
        rid = req["id"]
        start, end, people = req["start"], req["end"], req["people"]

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
            if all(end <= s or start >= e for s, e in busy[r["id"]]):
                chosen = r
                break

        if chosen is None:
            bookings.append({"id": rid, "room": None, "reason": "no_room"})
        else:
            busy[chosen["id"]].append((start, end))
            bookings.append({"id": rid, "room": chosen["id"], "reason": None})

    return {"bookings": bookings}

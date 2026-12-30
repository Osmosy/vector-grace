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

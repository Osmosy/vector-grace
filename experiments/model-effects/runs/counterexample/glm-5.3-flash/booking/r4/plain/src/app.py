# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи booking</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes>APP.BOOK APP.CANDIDATES APP.REJECT</log-codes>
# </module-contract>
from src.log import emit


def solve(data: dict) -> dict:
    rooms = data.get("rooms", [])
    bookings = []
    taken = []  # {"room": id, "start": s, "end": e} — только принятые заявки

    for req in data.get("requests", []):
        rid = req["id"]
        start, end, people = req["start"], req["end"], req["people"]

        if end <= start:
            emit("M-APP", "APP.REJECT", "c-1", level="INFO", req=["REQ-0001"],
                 detail={"request": rid, "reason": "bad_time"})
            bookings.append({"id": rid, "room": None, "reason": "bad_time"})
            continue

        fitting = [r for r in rooms if r["seats"] >= people]
        if not fitting:
            emit("M-APP", "APP.REJECT", "c-1", level="INFO", req=["REQ-0002"],
                 detail={"request": rid, "reason": "too_big"})
            bookings.append({"id": rid, "room": None, "reason": "too_big"})
            continue

        free = [r for r in fitting
                if all(t["room"] != r["id"] or t["end"] <= start or end <= t["start"]
                       for t in taken)]

        emit("M-APP", "APP.CANDIDATES", "c-1", level="INFO",
             req=["REQ-0004", "REQ-0005"],
             detail={"request": rid, "count": len(free),
                     "rooms": [r["id"] for r in free],
                     "fitting": len(fitting)})

        if not free:
            emit("M-APP", "APP.REJECT", "c-1", level="INFO", req=["REQ-0005"],
                 detail={"request": rid, "reason": "no_room"})
            bookings.append({"id": rid, "room": None, "reason": "no_room"})
            continue

        chosen = min(free, key=lambda r: (r["seats"], rooms.index(r)))
        emit("M-APP", "APP.BOOK", "c-1", level="INFO", req=["REQ-0003", "REQ-0004"],
             detail={"request": rid, "room": chosen["id"],
                     "seats": chosen["seats"], "start": start, "end": end})
        taken.append({"room": chosen["id"], "start": start, "end": end})
        bookings.append({"id": rid, "room": chosen["id"], "reason": None})

    return {"bookings": bookings}

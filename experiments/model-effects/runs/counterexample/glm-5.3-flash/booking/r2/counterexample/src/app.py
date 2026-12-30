# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи booking</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes>APP.BOOK APP.REJECT APP.REQUEST</log-codes>
# </module-contract>
from src.log import emit


def solve(data: dict) -> dict:
    rooms = data.get("rooms", [])
    bookings = []

    for req in data.get("requests", []):
        rid = req.get("id")
        start = req.get("start")
        end = req.get("end")
        people = req.get("people", 0)
        emit("M-APP", "APP.REQUEST", "c-1", level="INFO", req=["REQ-0001"],
             detail={"id": rid, "start": start, "end": end, "people": people})

        if end is None or start is None or end <= start:
            emit("M-APP", "APP.REJECT", "c-1", level="INFO", req=["REQ-0001"],
                 detail={"id": rid, "reason": "bad_time"})
            bookings.append({"id": rid, "room": None, "reason": "bad_time"})
            continue

        fitting = [r for r in rooms if r.get("seats", 0) >= people]
        if not fitting:
            emit("M-APP", "APP.REJECT", "c-1", level="INFO", req=["REQ-0002"],
                 detail={"id": rid, "reason": "too_big"})
            bookings.append({"id": rid, "room": None, "reason": "too_big"})
            continue

        free = []
        for r in fitting:
            busy = any(
                b["room"] == r["id"] and b["start"] < end and start < b["end"]
                for b in bookings
                if b.get("room") is not None
            )
            if not busy:
                free.append(r)

        if not free:
            emit("M-APP", "APP.REJECT", "c-1", level="INFO", req=["REQ-0003", "REQ-0005"],
                 detail={"id": rid, "reason": "no_room"})
            bookings.append({"id": rid, "room": None, "reason": "no_room"})
            continue

        chosen = min(free, key=lambda r: (r.get("seats", 0), rooms.index(r)))
        emit("M-APP", "APP.BOOK", "c-1", level="INFO", req=["REQ-0003", "REQ-0004"],
             detail={"id": rid, "room": chosen["id"], "seats": chosen.get("seats", 0),
                     "start": start, "end": end})
        bookings.append({"id": rid, "room": chosen["id"], "reason": None,
                         "start": start, "end": end})

    return {"bookings": [
        {"id": b["id"], "room": b["room"], "reason": b.get("reason")}
        for b in bookings
    ]}

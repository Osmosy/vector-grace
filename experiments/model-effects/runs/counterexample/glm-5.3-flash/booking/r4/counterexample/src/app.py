# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи booking</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes>APP.BOOKED APP.NO_OVERLAP APP.REQUEST.RECEIVED APP.REQUEST.REJECTED APP.ROOM.SELECTED</log-codes>
# </module-contract>
def solve(data: dict) -> dict:
    from src.log import emit

    rooms = data.get("rooms", [])
    bookings = []
    taken = []  # только принятые брони: room, start, end

    for req in data.get("requests", []):
        rid = req.get("id")
        start = req.get("start")
        end = req.get("end")
        people = req.get("people")
        emit("M-APP", "APP.REQUEST.RECEIVED", "c-1", level="INFO",
             req=["REQ-0001", "REQ-0002", "REQ-0003", "REQ-0004", "REQ-0005"],
             detail={"request_id": rid, "start": start, "end": end, "people": people})

        if end is None or start is None or end <= start:
            emit("M-APP", "APP.REQUEST.REJECTED", "c-1", level="INFO",
                 req=["REQ-0001"],
                 detail={"request_id": rid, "reason": "bad_time"})
            bookings.append({"id": rid, "room": None, "reason": "bad_time"})
            continue

        fitting = [r for r in rooms if r.get("seats", 0) >= people]
        if not fitting:
            emit("M-APP", "APP.REQUEST.REJECTED", "c-1", level="INFO",
                 req=["REQ-0002"],
                 detail={"request_id": rid, "reason": "too_big"})
            bookings.append({"id": rid, "room": None, "reason": "too_big"})
            continue

        free = []
        for r in fitting:
            occupied = any(
                t["room"] == r["id"] and t["start"] < end and start < t["end"]
                for t in taken
            )
            if not occupied:
                free.append(r)

        if not free:
            emit("M-APP", "APP.REQUEST.REJECTED", "c-1", level="INFO",
                 req=["REQ-0003", "REQ-0005"],
                 detail={"request_id": rid, "reason": "no_room"})
            bookings.append({"id": rid, "room": None, "reason": "no_room"})
            continue

        best = min(free, key=lambda r: (r.get("seats", 0), rooms.index(r)))
        emit("M-APP", "APP.ROOM.SELECTED", "c-1", level="INFO",
             req=["REQ-0004"],
             detail={"request_id": rid, "candidates": len(free), "room": best["id"]})
        emit("M-APP", "APP.NO_OVERLAP", "c-1", level="INFO",
             req=["REQ-0003"],
             detail={"request_id": rid, "room": best["id"], "start": start, "end": end})
        emit("M-APP", "APP.BOOKED", "c-1", level="INFO",
             req=["REQ-0003", "REQ-0004", "REQ-0005"],
             detail={"request_id": rid, "room": best["id"], "start": start, "end": end})
        taken.append({"room": best["id"], "start": start, "end": end})
        bookings.append({"id": rid, "room": best["id"], "reason": None})

    return {"bookings": bookings}

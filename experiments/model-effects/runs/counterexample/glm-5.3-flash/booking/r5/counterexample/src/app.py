# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи booking</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes>APP.BOOK APP.CANDIDATES APP.CAPACITY APP.OVERLAP APP.REJECT APP.REQUEST APP.SELECT</log-codes>
# </module-contract>
def solve(data: dict) -> dict:
    from src.log import emit

    rooms = data.get("rooms", [])
    bookings = []

    for req in data.get("requests", []):
        rid = req.get("id")
        start = req.get("start")
        end = req.get("end")
        people = req.get("people")

        emit("M-APP", "APP.REQUEST", "c-1", level="INFO", req=["REQ-0001"],
             detail={"id": rid, "start": start, "end": end, "people": people})

        # REQ-0001
        if end is None or start is None or end <= start:
            emit("M-APP", "APP.REJECT", "c-1", level="INFO", req=["REQ-0001"],
                 detail={"id": rid, "reason": "bad_time"})
            bookings.append({"id": rid, "room": None, "reason": "bad_time"})
            continue

        # REQ-0002
        max_seats = max((r.get("seats", 0) for r in rooms), default=0)
        fits = bool(rooms) and people <= max_seats
        emit("M-APP", "APP.CAPACITY", "c-1", level="INFO", req=["REQ-0002"],
             detail={"id": rid, "people": people, "max_seats": max_seats, "fits": fits})
        if not fits:
            emit("M-APP", "APP.REJECT", "c-1", level="INFO", req=["REQ-0002"],
                 detail={"id": rid, "reason": "too_big"})
            bookings.append({"id": rid, "room": None, "reason": "too_big"})
            continue

        # REQ-0003: подходящие и свободные комнаты
        suitable = []
        for idx, room in enumerate(rooms):
            if room.get("seats", 0) >= people:
                suitable.append((idx, room))
        free = []
        for idx, room in suitable:
            overlap = False
            for b in bookings:
                if b.get("room") != room.get("id"):
                    continue
                if start < b["end"] and b["start"] < end:
                    overlap = True
                    emit("M-APP", "APP.OVERLAP", "c-1", level="INFO", req=["REQ-0003"],
                         detail={"id": rid, "room": room.get("id"),
                                 "busy_start": b["start"], "busy_end": b["end"]})
                    break
            if not overlap:
                free.append((idx, room))

        emit("M-APP", "APP.CANDIDATES", "c-1", level="INFO", req=["REQ-0005"],
             detail={"id": rid, "suitable": len(suitable), "free": len(free)})

        if not free:
            emit("M-APP", "APP.REJECT", "c-1", level="INFO", req=["REQ-0005"],
                 detail={"id": rid, "reason": "no_room"})
            bookings.append({"id": rid, "room": None, "reason": "no_room"})
            continue

        # REQ-0004: минимум по seats, при равенстве — меньший индекс
        best_idx, best = free[0]
        for idx, room in free:
            if room.get("seats", 0) < best.get("seats", 0):
                best_idx, best = idx, room
        minimal = all(
            best.get("seats", 0) <= room.get("seats", 0) for _, room in free
        ) and all(
            best.get("seats", 0) != room.get("seats", 0) or best_idx <= idx
            for idx, room in free
        )
        emit("M-APP", "APP.SELECT", "c-1", level="INFO", req=["REQ-0004"],
             detail={"id": rid, "room": best.get("id"), "seats": best.get("seats"),
                     "minimal": minimal})
        emit("M-APP", "APP.BOOK", "c-1", level="INFO", req=["REQ-0003"],
             detail={"id": rid, "room": best.get("id"), "seats": best.get("seats"),
                     "start": start, "end": end})
        bookings.append({"id": rid, "room": best.get("id"), "reason": None,
                         "start": start, "end": end})

    result = [{"id": b["id"], "room": b["room"], "reason": b["reason"]} for b in bookings]
    return {"bookings": result}

# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи booking</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes>APP.BOOK APP.CANDIDATES APP.OVERLAP APP.REJECT APP.TIE_BROKEN_LATER</log-codes>
# </module-contract>
def solve(data):
    from src.log import emit

    rooms = data.get("rooms", [])
    bookings = []
    intervals = []  # (room_id, start, end) только для реальных броней

    for req in data.get("requests", []):
        rid = req.get("id")
        start = req.get("start")
        end = req.get("end")
        people = req.get("people")

        if end is None or start is None or end <= start:
            emit("M-APP", "APP.REJECT", "c-1", level="INFO",
                 req=["REQ-0001"], detail={"id": rid, "reason": "bad_time",
                                           "start": start, "end": end})
            bookings.append({"id": rid, "room": None, "reason": "bad_time"})
            continue

        fitting = [r for r in rooms if r["seats"] >= people]
        if not fitting:
            max_cap = max((r["seats"] for r in rooms), default=0)
            emit("M-APP", "APP.REJECT", "c-3", level="INFO",
                 req=["REQ-0002"], detail={"id": rid, "reason": "too_big",
                                           "people": people,
                                           "max_capacity": max_cap})
            bookings.append({"id": rid, "room": None, "reason": "too_big"})
            continue

        free = []
        for idx, r in enumerate(fitting):
            overlaps = any(rv == r["id"] and s < end and start < e
                           for rv, s, e in intervals)
            if not overlaps:
                free.append((r, idx))

        min_free_seats = min((r["seats"] for r, _ in free), default=None)
        emit("M-APP", "APP.CANDIDATES", "c-7", level="INFO",
             req=["REQ-0004"], detail={"id": rid,
                                       "free_count": len(free),
                                       "min_free_seats": min_free_seats})

        if not free:
            emit("M-APP", "APP.REJECT", "c-9", level="INFO",
                 req=["REQ-0005"], detail={"id": rid, "reason": "no_room",
                                           "people": people,
                                           "fitting_rooms": len(fitting)})
            bookings.append({"id": rid, "room": None, "reason": "no_room"})
            continue

        chosen, chosen_idx = None, None
        for r, idx in free:
            if chosen is None or r["seats"] < chosen["seats"]:
                chosen, chosen_idx = r, idx

        if min_free_seats is not None and chosen["seats"] > min_free_seats:
            emit("M-APP", "APP.TIE_BROKEN_LATER", "c-8", level="WARN",
                 req=["REQ-0004"], detail={"id": rid})
        is_min = min_free_seats is not None and chosen["seats"] == min_free_seats

        touching = any(rv == chosen["id"] and e == start
                       for rv, s, e in intervals)
        overlap = any(rv == chosen["id"] and s < end and start < e
                      for rv, s, e in intervals)
        if overlap:
            emit("M-APP", "APP.OVERLAP", "c-5", level="ERROR",
                 req=["REQ-0003"], detail={"id": rid, "room": chosen["id"]})

        emit("M-APP", "APP.BOOK", "c-6", level="INFO",
             req=["REQ-0003", "REQ-0004"], detail={"id": rid,
                                                   "room": chosen["id"],
                                                   "seats": chosen["seats"],
                                                   "room_index": chosen_idx,
                                                   "is_min_seats": is_min,
                                                   "touching": touching})
        intervals.append((chosen["id"], start, end))
        bookings.append({"id": rid, "room": chosen["id"], "reason": None})

    return {"bookings": bookings}

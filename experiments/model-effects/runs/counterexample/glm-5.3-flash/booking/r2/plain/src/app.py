# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи booking</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes>APP.OVERLAP.CHECK APP.REQUEST.BOOKED APP.REQUEST.RECEIVED APP.REQUEST.REJECTED APP.ROOM.ALL_BUSY APP.ROOM.CANDIDATE APP.ROOM.SELECTED</log-codes>
# </module-contract>
from src.log import emit


def solve(data: dict) -> dict:
    rooms = data.get("rooms", [])
    bookings = []
    times = {}

    for req in data.get("requests", []):
        rid = req["id"]
        start, end, people = req["start"], req["end"], req["people"]
        emit("M-APP", "APP.REQUEST.RECEIVED", "c-1", level="INFO",
             req=["REQ-0001"], detail={"request_id": rid, "start": start,
                                       "end": end, "people": people})

        if end <= start:
            emit("M-APP", "APP.REQUEST.REJECTED", "c-1", level="INFO",
                 req=["REQ-0001"], detail={"request_id": rid, "reason": "bad_time"})
            bookings.append({"id": rid, "room": None, "reason": "bad_time"})
            continue

        fitting = [r for r in rooms if r["seats"] >= people]
        if not fitting:
            emit("M-APP", "APP.REQUEST.REJECTED", "c-3", level="INFO",
                 req=["REQ-0002"], detail={"request_id": rid, "reason": "too_big",
                                           "people": people})
            bookings.append({"id": rid, "room": None, "reason": "too_big"})
            continue

        candidates = []
        for idx, room in enumerate(fitting):
            overlap = any(
                b["room"] == room["id"] and times[b["id"]][0] < end and start < times[b["id"]][1]
                for b in bookings if b["room"] is not None
            )
            emit("M-APP", "APP.OVERLAP.CHECK", "c-5", level="INFO",
                 req=["REQ-0003"], detail={"request_id": rid, "room": room["id"],
                                           "overlap": overlap})
            if not overlap:
                candidates.append((idx, room))
                emit("M-APP", "APP.ROOM.CANDIDATE", "c-7", level="INFO",
                     req=["REQ-0004"], detail={"request_id": rid, "room": room["id"],
                                               "seats": room["seats"], "room_index": idx})

        if not candidates:
            emit("M-APP", "APP.ROOM.ALL_BUSY", "c-9", level="INFO",
                 req=["REQ-0005"], detail={"request_id": rid})
            emit("M-APP", "APP.REQUEST.REJECTED", "c-9", level="INFO",
                 req=["REQ-0005"], detail={"request_id": rid, "reason": "no_room"})
            bookings.append({"id": rid, "room": None, "reason": "no_room"})
            continue

        best_idx, best = candidates[0]
        for idx, room in candidates:
            if room["seats"] < best["seats"]:
                best_idx, best = idx, room
        better_exists = any(r["seats"] < best["seats"] for _, r in candidates)
        earlier_tie_exists = any(i < best_idx and r["seats"] == best["seats"]
                                 for i, r in candidates)
        emit("M-APP", "APP.ROOM.SELECTED", "c-7", level="INFO",
             req=["REQ-0004"], detail={"request_id": rid, "room": best["id"],
                                       "seats": best["seats"], "room_index": best_idx,
                                       "better_exists": better_exists,
                                       "earlier_tie_exists": earlier_tie_exists})
        touch = any(times[b["id"]][1] == start or times[b["id"]][0] == end
                    for b in bookings if b["room"] == best["id"])
        emit("M-APP", "APP.REQUEST.BOOKED", "c-6", level="INFO",
             req=["REQ-0003", "REQ-0004"], detail={"request_id": rid, "room": best["id"],
                                                   "start": start, "end": end,
                                                   "conflict": False, "touch": touch})
        times[rid] = (start, end)
        bookings.append({"id": rid, "room": best["id"], "reason": None})

    return {"bookings": bookings}

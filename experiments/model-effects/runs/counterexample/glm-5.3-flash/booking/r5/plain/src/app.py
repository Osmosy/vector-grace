# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи booking</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes>APP.BOOKED APP.OVERLAP_CHECK APP.REQUEST_REJECTED APP.ROOM_CANDIDATE APP.ROOM_PICKED</log-codes>
# </module-contract>
from src.log import emit


def solve(data: dict) -> dict:
    rooms = data.get("rooms", [])
    bookings_out = []
    busy = {r["id"]: [] for r in rooms}

    for req in data.get("requests", []):
        rid = req["id"]
        start, end, people = req["start"], req["end"], req["people"]

        if end <= start:
            emit("M-APP", "APP.REQUEST_REJECTED", rid, level="INFO",
                 req=["REQ-0001"], detail={"reason": "bad_time", "valid": False,
                                           "start": start, "end": end})
            bookings_out.append({"id": rid, "room": None, "reason": "bad_time"})
            continue

        candidates = [r for r in rooms if r["seats"] >= people]
        too_big = not candidates
        if too_big:
            emit("M-APP", "APP.REQUEST_REJECTED", rid, level="INFO",
                 req=["REQ-0002"], detail={"reason": "too_big", "valid": False,
                                           "people": people})
            bookings_out.append({"id": rid, "room": None, "reason": "too_big"})
            continue

        infos = []
        for idx, room in enumerate(candidates):
            overlap = any(not (end <= s or start >= e)
                          for (s, e) in busy[room["id"]])
            infos.append({"room": room, "idx": idx,
                          "fits": True, "free": not overlap,
                          "overlap": overlap})

        free = [c for c in infos if c["free"]]
        best = min(free, key=lambda c: (c["room"]["seats"], c["idx"])) if free else None

        for c in infos:
            better = any((o["room"]["seats"] < c["room"]["seats"] or
                          (o["room"]["seats"] == c["room"]["seats"] and o["idx"] < c["idx"]))
                         for o in free)
            emit("M-APP", "APP.ROOM_CANDIDATE", rid, level="INFO",
                 req=["REQ-0002", "REQ-0004", "REQ-0005"],
                 detail={"room": c["room"]["id"], "seats": c["room"]["seats"],
                         "fits": c["fits"], "free": c["free"],
                         "picked": c is best,
                         "better_exists": better,
                         "too_big_req": too_big})

        for c in infos:
            emit("M-APP", "APP.OVERLAP_CHECK", rid, level="INFO",
                 req=["REQ-0003"], detail={"room": c["room"]["id"],
                                           "overlap": c["overlap"],
                                           "picked": c is best,
                                           "start": start, "end": end})

        if best is None:
            emit("M-APP", "APP.REQUEST_REJECTED", rid, level="INFO",
                 req=["REQ-0005"], detail={"reason": "no_room", "valid": False,
                                           "had_busy_only": True})
            bookings_out.append({"id": rid, "room": None, "reason": "no_room"})
            continue

        emit("M-APP", "APP.ROOM_PICKED", rid, level="INFO",
             req=["REQ-0004"],
             detail={"room": best["room"]["id"], "seats": best["room"]["seats"],
                     "start": start, "end": end})
        emit("M-APP", "APP.BOOKED", rid, level="INFO",
             req=["REQ-0003", "REQ-0004", "REQ-0005"],
             detail={"room": best["room"]["id"], "valid": True,
                     "had_busy_only": False, "start": start, "end": end})
        busy[best["room"]["id"]].append((start, end))
        bookings_out.append({"id": rid, "room": best["room"]["id"], "reason": None})

    return {"bookings": bookings_out}

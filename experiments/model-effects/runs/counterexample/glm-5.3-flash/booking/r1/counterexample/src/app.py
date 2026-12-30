# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи booking</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes>APP.BOOK APP.CAPACITY APP.CHECK APP.PICK APP.REJECT APP.REQUEST</log-codes>
# </module-contract>
from src.log import emit


def solve(data: dict) -> dict:
    rooms = data.get("rooms", [])
    order = {r["id"]: i for i, r in enumerate(rooms)}
    busy = {r["id"]: [] for r in rooms}
    result = []

    for req in data.get("requests", []):
        rid, s, e, p = req["id"], req["start"], req["end"], req["people"]
        emit("M-APP", "APP.REQUEST", "c-1", level="INFO", req=["REQ-0001"],
             detail={"id": rid, "start": s, "end": e, "people": p})

        # REQ-0001: bad_time
        if e <= s:
            emit("M-APP", "APP.REJECT", "c-1", level="INFO", req=["REQ-0001"],
                 detail={"id": rid, "reason": "bad_time"})
            result.append({"id": rid, "room": None, "reason": "bad_time"})
            continue

        fitting = [r for r in rooms if r["seats"] >= p]
        emit("M-APP", "APP.CAPACITY", "c-1", level="INFO", req=["REQ-0002", "REQ-0005"],
             detail={"id": rid, "fit": len(fitting)})

        # REQ-0002: too_big
        if not fitting:
            emit("M-APP", "APP.REJECT", "c-1", level="INFO", req=["REQ-0002"],
                 detail={"id": rid, "reason": "too_big"})
            result.append({"id": rid, "room": None, "reason": "too_big"})
            continue

        free = [r for r in fitting
                if all(e <= bs or s >= be for bs, be in busy[r["id"]])]

        # REQ-0005: no_room
        if not free:
            emit("M-APP", "APP.REJECT", "c-1", level="INFO", req=["REQ-0005"],
                 detail={"id": rid, "reason": "no_room"})
            result.append({"id": rid, "room": None, "reason": "no_room"})
            continue

        # REQ-0004: минимальное число мест, при равенстве — раньше в списке
        free.sort(key=lambda r: (r["seats"], order[r["id"]]))
        pick = free[0]
        better = any((r["seats"], order[r["id"]]) < (pick["seats"], order[pick["id"]])
                     for r in free)
        emit("M-APP", "APP.PICK", "c-1", level="INFO", req=["REQ-0004"],
             detail={"id": rid, "room": pick["id"], "seats": pick["seats"],
                     "better_exists": better})

        # REQ-0003: проверка пересечения (стык разрешён)
        overlap = any(s < be and e > bs for bs, be in busy[pick["id"]])
        emit("M-APP", "APP.CHECK", "c-1", level="INFO", req=["REQ-0003"],
             detail={"id": rid, "room": pick["id"], "start": s, "end": e,
                     "overlap": overlap})

        busy[pick["id"]].append((s, e))
        emit("M-APP", "APP.BOOK", "c-1", level="INFO", req=["REQ-0003"],
             detail={"id": rid, "room": pick["id"], "start": s, "end": e})
        result.append({"id": rid, "room": pick["id"], "reason": None})

    return {"bookings": result}

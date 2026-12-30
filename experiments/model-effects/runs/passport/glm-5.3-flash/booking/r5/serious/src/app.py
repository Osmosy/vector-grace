# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи booking</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes></log-codes>
# </module-contract>
def solve(data: dict) -> dict:
    rooms = data.get("rooms", [])
    requests = data.get("requests", [])

    # Занятость каждой комнаты: список интервалов (start, end)
    busy = {room["id"]: [] for room in rooms}

    bookings = []
    for req in requests:
        rid = req["id"]
        start = req["start"]
        end = req["end"]
        people = req["people"]

        # REQ-0001
        if end <= start:
            bookings.append({"id": rid, "room": None, "reason": "bad_time"})
            continue

        # REQ-0002
        fitting = [r for r in rooms if r["seats"] >= people]
        if not fitting:
            bookings.append({"id": rid, "room": None, "reason": "too_big"})
            continue

        # REQ-0004: сортировка по местам, затем по позиции в списке
        fitting.sort(key=lambda r: (r["seats"], rooms.index(r)))

        chosen = None
        for room in fitting:
            intervals = busy[room["id"]]
            # REQ-0003: пересечение, если start < e и s < end; встык разрешён
            if all(end <= s or start >= e for s, e in intervals):
                chosen = room
                break

        if chosen is None:
            # REQ-0005
            bookings.append({"id": rid, "room": None, "reason": "no_room"})
        else:
            busy[chosen["id"]].append((start, end))
            bookings.append({"id": rid, "room": chosen["id"], "reason": None})

    return {"bookings": bookings}

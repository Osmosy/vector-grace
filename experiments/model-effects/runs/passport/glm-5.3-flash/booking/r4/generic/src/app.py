# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи booking</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes></log-codes>
# </module-contract>
def solve(data: dict) -> dict:
    rooms = data.get("rooms") or []
    requests = data.get("requests") or []

    # Отсортированный по вместимости список комнат: (seats, index, id)
    sorted_rooms = sorted(
        [(r["seats"], i, r["id"]) for i, r in enumerate(rooms)],
        key=lambda x: (x[0], x[1]),
    )
    max_seats = max((r["seats"] for r in rooms), default=0)

    # Занятость: room_id -> список (start, end)
    busy = {r["id"]: [] for r in rooms}

    bookings = []
    for req in requests:
        start = req["start"]
        end = req["end"]
        people = req["people"]

        if end <= start:
            bookings.append({"id": req["id"], "room": None, "reason": "bad_time"})
            continue

        if people > max_seats:
            bookings.append({"id": req["id"], "room": None, "reason": "too_big"})
            continue

        chosen = None
        for seats, _idx, room_id in sorted_rooms:
            if seats < people:
                continue
            conflict = False
            for (bs, be) in busy[room_id]:
                if start < be and bs < end:
                    conflict = True
                    break
            if not conflict:
                chosen = room_id
                break

        if chosen is None:
            bookings.append({"id": req["id"], "room": None, "reason": "no_room"})
        else:
            busy[chosen].append((start, end))
            bookings.append({"id": req["id"], "room": chosen, "reason": None})

    return {"bookings": bookings}

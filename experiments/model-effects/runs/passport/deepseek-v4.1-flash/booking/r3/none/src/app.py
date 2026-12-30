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

    occupied = [[] for _ in rooms]
    room_order = sorted(
        range(len(rooms)),
        key=lambda i: (rooms[i]["seats"], i),
    )
    bookings = []

    for request in requests:
        start = request["start"]
        end = request["end"]
        people = request["people"]

        if end <= start:
            bookings.append({
                "id": request["id"],
                "room": None,
                "reason": "bad_time",
            })
            continue

        if not any(room["seats"] >= people for room in rooms):
            bookings.append({
                "id": request["id"],
                "room": None,
                "reason": "too_big",
            })
            continue

        chosen_index = None
        for index in room_order:
            if rooms[index]["seats"] < people:
                continue

            is_free = all(
                end <= busy_start or busy_end <= start
                for busy_start, busy_end in occupied[index]
            )
            if is_free:
                chosen_index = index
                break

        if chosen_index is None:
            bookings.append({
                "id": request["id"],
                "room": None,
                "reason": "no_room",
            })
            continue

        occupied[chosen_index].append((start, end))
        bookings.append({
            "id": request["id"],
            "room": rooms[chosen_index]["id"],
            "reason": None,
        })

    return {"bookings": bookings}

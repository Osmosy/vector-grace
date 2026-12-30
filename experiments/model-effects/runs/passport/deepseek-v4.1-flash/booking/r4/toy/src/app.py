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

    schedules = {room["id"]: [] for room in rooms}
    bookings = []

    for request in requests:
        request_id = request["id"]
        start = request["start"]
        end = request["end"]
        people = request["people"]

        if end <= start:
            bookings.append({"id": request_id, "room": None, "reason": "bad_time"})
            continue

        suitable = [room for room in rooms if room["seats"] >= people]

        if not suitable:
            bookings.append({"id": request_id, "room": None, "reason": "too_big"})
            continue

        free = []
        for index, room in enumerate(suitable):
            occupied = schedules[room["id"]]
            is_free = all(
                end <= booked_start or booked_end <= start
                for booked_start, booked_end in occupied
            )
            if is_free:
                free.append((room["seats"], index, room))

        if not free:
            bookings.append({"id": request_id, "room": None, "reason": "no_room"})
            continue

        _, _, selected = min(free, key=lambda item: (item[0], item[1]))
        schedules[selected["id"]].append((start, end))
        bookings.append({"id": request_id, "room": selected["id"], "reason": None})

    return {"bookings": bookings}

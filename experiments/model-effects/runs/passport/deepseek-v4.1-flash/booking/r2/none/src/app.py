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
            bookings.append({
                "id": request_id,
                "room": None,
                "reason": "bad_time",
            })
            continue

        capable_rooms = [
            (index, room)
            for index, room in enumerate(rooms)
            if room["seats"] >= people
        ]

        if not capable_rooms:
            bookings.append({
                "id": request_id,
                "room": None,
                "reason": "too_big",
            })
            continue

        available_rooms = []
        for index, room in capable_rooms:
            room_id = room["id"]
            is_free = all(
                not (start < booked_end and booked_start < end)
                for booked_start, booked_end in schedules[room_id]
            )
            if is_free:
                available_rooms.append((room["seats"], index, room))

        if not available_rooms:
            bookings.append({
                "id": request_id,
                "room": None,
                "reason": "no_room",
            })
            continue

        _, _, chosen_room = min(available_rooms, key=lambda item: (item[0], item[1]))
        room_id = chosen_room["id"]
        schedules[room_id].append((start, end))

        bookings.append({
            "id": request_id,
            "room": room_id,
            "reason": None,
        })

    return {"bookings": bookings}

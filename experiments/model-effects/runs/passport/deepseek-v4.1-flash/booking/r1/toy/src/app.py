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

    bookings = []
    room_bookings = {id(room): [] for room in rooms}

    for request in requests:
        request_id = request.get("id")
        start = request.get("start")
        end = request.get("end")
        people = request.get("people")

        if end <= start:
            bookings.append({
                "id": request_id,
                "room": None,
                "reason": "bad_time",
            })
            continue

        suitable = [
            (index, room)
            for index, room in enumerate(rooms)
            if room.get("seats", 0) >= people
        ]

        if not suitable:
            bookings.append({
                "id": request_id,
                "room": None,
                "reason": "too_big",
            })
            continue

        suitable.sort(key=lambda item: (item[1].get("seats", 0), item[0]))

        selected_room = None
        for _, room in suitable:
            existing = room_bookings[id(room)]
            occupied = any(
                booking_start < end and start < booking_end
                for booking_start, booking_end in existing
            )
            if not occupied:
                selected_room = room
                break

        if selected_room is None:
            bookings.append({
                "id": request_id,
                "room": None,
                "reason": "no_room",
            })
            continue

        room_bookings[id(selected_room)].append((start, end))
        bookings.append({
            "id": request_id,
            "room": selected_room.get("id"),
            "reason": None,
        })

    return {"bookings": bookings}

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
    occupied = [[] for _ in rooms]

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

        fitting_rooms = [
            (index, room)
            for index, room in enumerate(rooms)
            if room.get("seats", 0) >= people
        ]

        if not fitting_rooms:
            bookings.append({
                "id": request_id,
                "room": None,
                "reason": "too_big",
            })
            continue

        best_index = None
        best_room = None

        for index, room in fitting_rooms:
            is_free = all(
                not (start < booked_end and booked_start < end)
                for booked_start, booked_end in occupied[index]
            )

            if not is_free:
                continue

            if (
                best_room is None
                or room.get("seats", 0) < best_room.get("seats", 0)
            ):
                best_index = index
                best_room = room

        if best_room is None:
            bookings.append({
                "id": request_id,
                "room": None,
                "reason": "no_room",
            })
            continue

        occupied[best_index].append((start, end))
        bookings.append({
            "id": request_id,
            "room": best_room.get("id"),
            "reason": None,
        })

    return {"bookings": bookings}

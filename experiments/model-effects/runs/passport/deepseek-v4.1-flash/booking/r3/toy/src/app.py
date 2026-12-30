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
    occupancy = {index: [] for index in range(len(rooms))}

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

        available = []
        for index, room in suitable:
            is_free = all(
                end <= booked_start or booked_end <= start
                for booked_start, booked_end in occupancy[index]
            )
            if is_free:
                available.append((index, room))

        if not available:
            bookings.append({
                "id": request_id,
                "room": None,
                "reason": "no_room",
            })
            continue

        index, room = min(
            available,
            key=lambda item: (item[1].get("seats", 0), item[0]),
        )
        occupancy[index].append((start, end))

        bookings.append({
            "id": request_id,
            "room": room.get("id"),
            "reason": None,
        })

    return {"bookings": bookings}

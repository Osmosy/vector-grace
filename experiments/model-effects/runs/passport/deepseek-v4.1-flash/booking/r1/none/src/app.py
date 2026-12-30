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

    busy = [[] for _ in rooms]
    bookings = []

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
            index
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

        available_rooms = []
        for index in fitting_rooms:
            is_free = all(
                end <= occupied_start or start >= occupied_end
                for occupied_start, occupied_end in busy[index]
            )
            if is_free:
                available_rooms.append(index)

        if not available_rooms:
            bookings.append({
                "id": request_id,
                "room": None,
                "reason": "no_room",
            })
            continue

        selected_index = min(
            available_rooms,
            key=lambda index: (rooms[index].get("seats", 0), index),
        )

        busy[selected_index].append((start, end))
        bookings.append({
            "id": request_id,
            "room": rooms[selected_index].get("id"),
            "reason": None,
        })

    return {"bookings": bookings}

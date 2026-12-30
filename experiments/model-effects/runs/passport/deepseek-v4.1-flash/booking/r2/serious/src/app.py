# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи booking</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes></log-codes>
# </module-contract>
from typing import Any


def solve(data: dict) -> dict:
    rooms = data.get("rooms", [])
    requests = data.get("requests", [])

    bookings_by_room: dict[Any, list[tuple[int, int]]] = {
        room["id"]: [] for room in rooms
    }
    bookings: list[dict] = []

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

        suitable_rooms = [
            room for room in rooms if room["seats"] >= people
        ]

        if not suitable_rooms:
            bookings.append({
                "id": request_id,
                "room": None,
                "reason": "too_big",
            })
            continue

        free_rooms = []
        for room in suitable_rooms:
            room_id = room["id"]
            is_free = all(
                end <= booked_start or booked_end <= start
                for booked_start, booked_end in bookings_by_room[room_id]
            )
            if is_free:
                free_rooms.append(room)

        if not free_rooms:
            bookings.append({
                "id": request_id,
                "room": None,
                "reason": "no_room",
            })
            continue

        selected_room = min(
            enumerate(free_rooms),
            key=lambda item: (item[1]["seats"], item[0]),
        )[1]
        selected_room_id = selected_room["id"]

        bookings_by_room[selected_room_id].append((start, end))
        bookings.append({
            "id": request_id,
            "room": selected_room_id,
            "reason": None,
        })

    return {"bookings": bookings}

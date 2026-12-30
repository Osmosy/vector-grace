# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи booking</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes></log-codes>
# </module-contract>
from typing import Any, Dict, List


def solve(data: dict) -> dict:
    rooms: List[Dict[str, Any]] = data.get("rooms", [])
    requests: List[Dict[str, Any]] = data.get("requests", [])

    schedules: Dict[Any, List[tuple[int, int]]] = {
        room["id"]: [] for room in rooms
    }
    bookings: List[Dict[str, Any]] = []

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

        suitable_rooms = [
            (index, room)
            for index, room in enumerate(rooms)
            if room["seats"] >= people
        ]

        if not suitable_rooms:
            bookings.append({
                "id": request_id,
                "room": None,
                "reason": "too_big",
            })
            continue

        suitable_rooms.sort(key=lambda item: (item[1]["seats"], item[0]))

        chosen_room = None
        for _, room in suitable_rooms:
            room_id = room["id"]
            is_free = all(
                not (start < booked_end and booked_start < end)
                for booked_start, booked_end in schedules[room_id]
            )
            if is_free:
                chosen_room = room
                break

        if chosen_room is None:
            bookings.append({
                "id": request_id,
                "room": None,
                "reason": "no_room",
            })
            continue

        room_id = chosen_room["id"]
        schedules[room_id].append((start, end))
        bookings.append({
            "id": request_id,
            "room": room_id,
            "reason": None,
        })

    return {"bookings": bookings}

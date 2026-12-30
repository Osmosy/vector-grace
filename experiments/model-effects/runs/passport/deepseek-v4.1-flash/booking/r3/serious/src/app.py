# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи booking</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes></log-codes>
# </module-contract>
from typing import Any, Dict, List


def solve(data: Dict[str, Any]) -> Dict[str, Any]:
    rooms: List[Dict[str, Any]] = data.get("rooms", [])
    requests: List[Dict[str, Any]] = data.get("requests", [])

    occupied: Dict[int, List[tuple]] = {index: [] for index in range(len(rooms))}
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

        suitable = [
            (room["seats"], index, room)
            for index, room in enumerate(rooms)
            if room["seats"] >= people
        ]

        if not suitable:
            bookings.append({
                "id": request_id,
                "room": None,
                "reason": "too_big",
            })
            continue

        suitable.sort(key=lambda item: (item[0], item[1]))

        chosen_index = None
        chosen_room = None

        for _, index, room in suitable:
            is_free = True
            for booked_start, booked_end in occupied[index]:
                if start < booked_end and booked_start < end:
                    is_free = False
                    break

            if is_free:
                chosen_index = index
                chosen_room = room
                break

        if chosen_room is None:
            bookings.append({
                "id": request_id,
                "room": None,
                "reason": "no_room",
            })
        else:
            occupied[chosen_index].append((start, end))
            bookings.append({
                "id": request_id,
                "room": chosen_room["id"],
                "reason": None,
            })

    return {"bookings": bookings}

# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи booking</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes>APP.BOOKED APP.REJECTED</log-codes>
# </module-contract>
from src.log import emit


def solve(data: dict) -> dict:
    rooms = data.get("rooms", [])
    requests = data.get("requests", [])

    room_bookings = {room["id"]: [] for room in rooms}
    result = []
    counter = 0

    for request in requests:
        counter += 1
        request_id = request.get("id")
        start = request.get("start")
        end = request.get("end")
        people = request.get("people")

        time_valid = end > start
        if not time_valid:
            reason = "bad_time"
            result.append({"id": request_id, "room": None, "reason": reason})
            emit(
                "M-APP",
                "APP.REJECTED",
                f"c-{counter}",
                level="INFO",
                req=["REQ-0001"],
                detail={
                    "request": request_id,
                    "start": start,
                    "end": end,
                    "people": people,
                    "time_valid": False,
                    "reason": reason,
                },
            )
            continue

        suitable = [
            (position, room)
            for position, room in enumerate(rooms)
            if room.get("seats", 0) >= people
        ]

        fits_any_room = bool(suitable)
        if not fits_any_room:
            reason = "too_big"
            result.append({"id": request_id, "room": None, "reason": reason})
            emit(
                "M-APP",
                "APP.REJECTED",
                f"c-{counter}",
                level="INFO",
                req=["REQ-0002"],
                detail={
                    "request": request_id,
                    "start": start,
                    "end": end,
                    "people": people,
                    "time_valid": True,
                    "fits_any_room": False,
                    "reason": reason,
                },
            )
            continue

        free_suitable = []
        for position, room in suitable:
            occupied = room_bookings[room["id"]]
            is_free = all(
                end <= existing["start"] or existing["end"] <= start
                for existing in occupied
            )
            if is_free:
                free_suitable.append((position, room))

        has_free_suitable = bool(free_suitable)
        if not has_free_suitable:
            reason = "no_room"
            result.append({"id": request_id, "room": None, "reason": reason})
            emit(
                "M-APP",
                "APP.REJECTED",
                f"c-{counter}",
                level="INFO",
                req=["REQ-0005"],
                detail={
                    "request": request_id,
                    "start": start,
                    "end": end,
                    "people": people,
                    "time_valid": True,
                    "fits_any_room": True,
                    "has_free_suitable": False,
                    "reason": reason,
                },
            )
            continue

        minimum_seats = min(room["seats"] for _, room in free_suitable)
        minimum_rooms = [
            (position, room)
            for position, room in free_suitable
            if room["seats"] == minimum_seats
        ]
        tie_exists = len(minimum_rooms) > 1

        selected_position, selected_room = min(
            free_suitable,
            key=lambda item: (item[1]["seats"], item[0]),
        )

        occupied = room_bookings[selected_room["id"]]
        touching_previous = any(
            existing["end"] == start or existing["start"] == end
            for existing in occupied
        )

        room_bookings[selected_room["id"]].append(
            {"start": start, "end": end, "request": request_id}
        )
        result.append(
            {"id": request_id, "room": selected_room["id"], "reason": None}
        )

        emit(
            "M-APP",
            "APP.BOOKED",
            f"c-{counter}",
            level="INFO",
            req=["REQ-0003", "REQ-0004", "REQ-0005"],
            detail={
                "request": request_id,
                "room": selected_room["id"],
                "start": start,
                "end": end,
                "people": people,
                "time_valid": True,
                "fits_any_room": True,
                "has_free_suitable": True,
                "overlap_free": True,
                "selected_min_seats": True,
                "tie_exists": tie_exists,
                "selected_earliest": True,
                "touching_previous": touching_previous,
            },
        )

    return {"bookings": result}

# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи booking</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes>APP.ACCEPTED APP.CHECKED APP.REJECTED</log-codes>
# </module-contract>
from src.log import emit


def solve(data: dict) -> dict:
    rooms = data.get("rooms", [])
    requests = data.get("requests", [])
    room_bookings = {room["id"]: [] for room in rooms}
    bookings = []

    overlap_rule = "HALF_OPEN_END_LE_START"

    for index, request in enumerate(requests, start=1):
        request_id = request.get("id")
        start = request["start"]
        end = request["end"]
        people = request["people"]
        correlation_id = f"c-{index}"

        time_valid = end > start
        suitable_indices = [
            room_index
            for room_index, room in enumerate(rooms)
            if room["seats"] >= people
        ]
        fits_any_room = len(suitable_indices) > 0

        if not time_valid:
            reason = "bad_time"
            detail = {
                "request_id": request_id,
                "time_valid": False,
                "fits_any_room": fits_any_room,
                "reason": reason,
                "suitable_room_count": len(suitable_indices),
                "free_suitable_room_count": 0,
            }
            emit(
                "M-APP",
                "APP.REJECTED",
                correlation_id,
                level="INFO",
                req=["REQ-0001"],
                detail=detail,
            )
            bookings.append(
                {"id": request_id, "room": None, "reason": reason}
            )
            continue

        room_checks = {}
        for room_index, room in enumerate(rooms):
            room_id = room["id"]
            intervals = room_bookings.get(room_id, [])

            overlap_count = sum(
                1
                for booked_start, booked_end in intervals
                if booked_start < end and start < booked_end
            )
            touch_count = sum(
                1
                for booked_start, booked_end in intervals
                if booked_end == start or booked_start == end
            )
            free_by_time = overlap_count == 0

            room_checks[room_index] = {
                "overlap_count": overlap_count,
                "touch_count": touch_count,
                "free_by_time": free_by_time,
            }

            emit(
                "M-APP",
                "APP.CHECKED",
                correlation_id,
                level="INFO",
                req=["REQ-0003", "REQ-0004", "REQ-0005"],
                detail={
                    "request_id": request_id,
                    "room": room_id,
                    "room_index": room_index,
                    "seats": room["seats"],
                    "suitable": room["seats"] >= people,
                    "overlap_rule": overlap_rule,
                    "overlap_count": overlap_count,
                    "touch_count": touch_count,
                    "free_by_time": free_by_time,
                },
            )

        if not fits_any_room:
            reason = "too_big"
            emit(
                "M-APP",
                "APP.REJECTED",
                correlation_id,
                level="INFO",
                req=["REQ-0002"],
                detail={
                    "request_id": request_id,
                    "time_valid": True,
                    "fits_any_room": False,
                    "reason": reason,
                    "suitable_room_count": 0,
                    "free_suitable_room_count": 0,
                },
            )
            bookings.append(
                {"id": request_id, "room": None, "reason": reason}
            )
            continue

        free_suitable_indices = [
            room_index
            for room_index in suitable_indices
            if room_checks[room_index]["free_by_time"]
        ]
        free_suitable_count = len(free_suitable_indices)

        if free_suitable_count == 0:
            reason = "no_room"
            emit(
                "M-APP",
                "APP.REJECTED",
                correlation_id,
                level="INFO",
                req=["REQ-0005"],
                detail={
                    "request_id": request_id,
                    "time_valid": True,
                    "fits_any_room": True,
                    "reason": reason,
                    "suitable_room_count": len(suitable_indices),
                    "free_suitable_room_count": 0,
                },
            )
            bookings.append(
                {"id": request_id, "room": None, "reason": reason}
            )
            continue

        minimum_seats = min(
            rooms[room_index]["seats"]
            for room_index in free_suitable_indices
        )
        minimum_candidates = [
            room_index
            for room_index in free_suitable_indices
            if rooms[room_index]["seats"] == minimum_seats
        ]
        selected_index = min(minimum_candidates)
        selected_room = rooms[selected_index]

        selected_seats_is_min = (
            selected_room["seats"] == minimum_seats
        )
        selected_is_first_min_index = (
            selected_index == min(minimum_candidates)
        )
        choice_ok = (
            selected_seats_is_min and selected_is_first_min_index
        )
        selected_overlap_count = room_checks[selected_index][
            "overlap_count"
        ]

        emit(
            "M-APP",
            "APP.ACCEPTED",
            correlation_id,
            level="INFO",
            req=["REQ-0003", "REQ-0004"],
            detail={
                "request_id": request_id,
                "room": selected_room["id"],
                "room_index": selected_index,
                "seats": selected_room["seats"],
                "time_valid": True,
                "fits_any_room": True,
                "free_suitable_count": free_suitable_count,
                "minimum_seats": minimum_seats,
                "selected_seats_is_min": selected_seats_is_min,
                "tie_count": len(minimum_candidates),
                "selected_is_first_min_index": selected_is_first_min_index,
                "choice_ok": choice_ok,
                "overlap_rule": overlap_rule,
                "overlap_count": selected_overlap_count,
            },
        )

        room_bookings[selected_room["id"]].append((start, end))
        bookings.append(
            {
                "id": request_id,
                "room": selected_room["id"],
                "reason": None,
            }
        )

    return {"bookings": bookings}

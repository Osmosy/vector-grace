# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи booking</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes>APP.ASSIGNMENT APP.CHOICE APP.DECISION APP.INTERVAL</log-codes>
# </module-contract>
from src.log import emit


def _overlap(a_start, a_end, b_start, b_end):
    return a_start < b_end and b_start < a_end


def _touches(a_start, a_end, b_start, b_end):
    return a_start == b_end or a_end == b_start


def solve(data: dict) -> dict:
    rooms = data.get("rooms", []) or []
    requests = data.get("requests", []) or []
    bookings_by_room = [[] for _ in rooms]
    result_bookings = []

    for position, request in enumerate(requests):
        request_id = request.get("id")
        correlation_id = request_id if request_id is not None else "request-{0}".format(position)
        start = request.get("start")
        end = request.get("end")
        people = request.get("people")

        time_valid = start is not None and end is not None and end > start
        capacity_sufficient = any(room.get("seats", 0) >= people for room in rooms)

        if not time_valid:
            detail = {
                "request_id": request_id,
                "start": start,
                "end": end,
                "people": people,
                "time_valid": False,
                "capacity_sufficient": capacity_sufficient,
                "outcome": "rejected",
                "reason": "bad_time",
                "selected_room": None
            }
            emit(
                "M-APP",
                "APP.DECISION",
                correlation_id,
                level="INFO",
                req=["REQ-0001"],
                detail=detail,
            )
            result_bookings.append({"id": request_id, "room": None, "reason": "bad_time"})
            continue

        if not capacity_sufficient:
            detail = {
                "request_id": request_id,
                "start": start,
                "end": end,
                "people": people,
                "time_valid": True,
                "capacity_sufficient": False,
                "outcome": "rejected",
                "reason": "too_big",
                "selected_room": None
            }
            emit(
                "M-APP",
                "APP.DECISION",
                correlation_id,
                level="INFO",
                req=["REQ-0002"],
                detail=detail,
            )
            result_bookings.append({"id": request_id, "room": None, "reason": "too_big"})
            continue

        eligible_indices = [
            index
            for index, room in enumerate(rooms)
            if room.get("seats", 0) >= people
        ]
        available_indices = []

        for index in eligible_indices:
            room = rooms[index]
            room_bookings = bookings_by_room[index]
            occupied = False

            for existing in room_bookings:
                overlap = _overlap(
                    start,
                    end,
                    existing["start"],
                    existing["end"],
                )
                boundary_touch = _touches(
                    start,
                    end,
                    existing["start"],
                    existing["end"],
                )
                compatible = not overlap

                emit(
                    "M-APP",
                    "APP.INTERVAL",
                    correlation_id,
                    level="INFO",
                    req=["REQ-0003"],
                    detail={
                        "request_id": request_id,
                        "room": room.get("id"),
                        "existing_id": existing.get("id"),
                        "start": start,
                        "end": end,
                        "existing_start": existing["start"],
                        "existing_end": existing["end"],
                        "overlap": overlap,
                        "boundary_touch": boundary_touch,
                        "compatible": compatible
                    },
                )

                if overlap:
                    occupied = True

            if not occupied:
                available_indices.append(index)

        available_count = len(available_indices)

        if available_count == 0:
            detail = {
                "request_id": request_id,
                "start": start,
                "end": end,
                "people": people,
                "time_valid": True,
                "capacity_sufficient": True,
                "available_count": 0,
                "outcome": "rejected",
                "reason": "no_room",
                "selected_room": None
            }
            emit(
                "M-APP",
                "APP.DECISION",
                correlation_id,
                level="INFO",
                req=["REQ-0005"],
                detail=detail,
            )
            result_bookings.append({"id": request_id, "room": None, "reason": "no_room"})
            continue

        min_seats = min(rooms[index].get("seats", 0) for index in available_indices)
        min_indices = [
            index
            for index in available_indices
            if rooms[index].get("seats", 0) == min_seats
        ]
        first_min_index = min(min_indices)

        chosen_index = min(
            available_indices,
            key=lambda index: (rooms[index].get("seats", 0), index),
        )
        chosen_room = rooms[chosen_index]
        chosen_seats = chosen_room.get("seats", 0)

        chosen_is_min = chosen_seats == min_seats
        has_smaller_available = any(
            rooms[index].get("seats", 0) < chosen_seats
            for index in available_indices
        )
        tie_available = len(min_indices) > 1
        tie_break_correct = chosen_index == first_min_index

        emit(
            "M-APP",
            "APP.CHOICE",
            correlation_id,
            level="INFO",
            req=["REQ-0004"],
            detail={
                "request_id": request_id,
                "available_count": available_count,
                "chosen_room": chosen_room.get("id"),
                "chosen_index": chosen_index,
                "chosen_seats": chosen_seats,
                "min_seats": min_seats,
                "min_index": first_min_index,
                "chosen_is_min": chosen_is_min,
                "has_smaller_available": has_smaller_available,
                "tie_available": tie_available,
                "tie_break_correct": tie_break_correct
            },
        )

        selected_bookings = bookings_by_room[chosen_index]
        overlap_count = sum(
            1
            for existing in selected_bookings
            if _overlap(start, end, existing["start"], existing["end"])
        )
        touches_existing = any(
            _touches(start, end, existing["start"], existing["end"])
            for existing in selected_bookings
        )

        emit(
            "M-APP",
            "APP.ASSIGNMENT",
            correlation_id,
            level="INFO",
            req=["REQ-0003"],
            detail={
                "request_id": request_id,
                "room": chosen_room.get("id"),
                "selected_room": chosen_room.get("id"),
                "selected_seats": chosen_seats,
                "chosen_index": chosen_index,
                "overlap_count": overlap_count,
                "touches_existing": touches_existing
            },
        )

        selected_bookings.append(
            {
                "id": request_id,
                "start": start,
                "end": end,
                "people": people,
            }
        )

        result_bookings.append(
            {
                "id": request_id,
                "room": chosen_room.get("id"),
                "reason": None
            }
        )

        emit(
            "M-APP",
            "APP.DECISION",
            correlation_id,
            level="INFO",
            req=["REQ-0003", "REQ-0004"],
            detail={
                "request_id": request_id,
                "start": start,
                "end": end,
                "people": people,
                "time_valid": True,
                "capacity_sufficient": True,
                "available_count": available_count,
                "outcome": "assigned",
                "reason": None,
                "selected_room": chosen_room.get("id")
            },
        )

    return {"bookings": result_bookings}

# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи booking</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes>APP.INTERVAL.CHECKED APP.REQUEST.DECIDED APP.ROOM.CONSIDERED APP.RUN.STARTED</log-codes>
# </module-contract>
from src.log import emit

ALL_REQS = ["REQ-0001", "REQ-0002", "REQ-0003", "REQ-0004", "REQ-0005"]


def solve(data: dict) -> dict:
    rooms = data.get("rooms", [])
    requests = data.get("requests", [])

    emit(
        "M-APP",
        "APP.RUN.STARTED",
        "c-1",
        level="INFO",
        req=ALL_REQS,
        detail={"rooms": len(rooms), "requests": len(requests)},
    )

    bookings_by_room = {}
    result_bookings = []

    for req in requests:
        request_id = req["id"]
        start = req["start"]
        end = req["end"]
        people = req["people"]

        time_ordered = end > start

        if not time_ordered:
            fits_any_room = any(room.get("seats", 0) >= people for room in rooms)
            reason = "bad_time"
            room_id = None
            decision = "rejected"
            has_free_suitable = False

            emit(
                "M-APP",
                "APP.REQUEST.DECIDED",
                "c-1",
                level="INFO",
                req=["REQ-0001"],
                detail={
                    "request_id": request_id,
                    "start": start,
                    "end": end,
                    "people": people,
                    "time_ordered": False,
                    "fits_any_room": fits_any_room,
                    "has_free_suitable": has_free_suitable,
                    "decision": decision,
                    "reason": reason,
                    "room": room_id,
                    "strict_overlap_count": 0,
                },
            )

            result_bookings.append(
                {"id": request_id, "room": None, "reason": reason}
            )
            continue

        room_info = []

        for room_index, room in enumerate(rooms):
            room_id = room["id"]
            seats = room.get("seats", 0)
            fits_people = seats >= people

            strict_overlap_count = 0
            touching_count = 0

            for existing in bookings_by_room.get(room_id, []):
                existing_start = existing["start"]
                existing_end = existing["end"]

                strict_overlap = (
                    start < existing_end and existing_start < end
                )
                boundary_touch = (
                    end == existing_start or existing_end == start
                )
                treated_as_blocking = strict_overlap

                if strict_overlap:
                    strict_overlap_count += 1
                if boundary_touch:
                    touching_count += 1

                emit(
                    "M-APP",
                    "APP.INTERVAL.CHECKED",
                    "c-1",
                    level="INFO",
                    req=["REQ-0003"],
                    detail={
                        "request_id": request_id,
                        "room_id": room_id,
                        "existing_request_id": existing["request_id"],
                        "strict_overlap": strict_overlap,
                        "boundary_touch": boundary_touch,
                        "treated_as_blocking": treated_as_blocking,
                    },
                )

            free = strict_overlap_count == 0

            room_info.append(
                {
                    "index": room_index,
                    "room_id": room_id,
                    "seats": seats,
                    "fits_people": fits_people,
                    "strict_overlap_count": strict_overlap_count,
                    "touching_count": touching_count,
                    "free": free,
                }
            )

        fits_any_room = any(info["fits_people"] for info in room_info)
        available = [
            info
            for info in room_info
            if info["fits_people"] and info["free"]
        ]
        has_free_suitable = len(available) > 0

        chosen = None
        if available:
            chosen = min(
                available,
                key=lambda info: (info["seats"], info["index"]),
            )

        chosen_index = chosen["index"] if chosen is not None else None
        chosen_seats = chosen["seats"] if chosen is not None else None

        for info in room_info:
            selected = chosen_index is not None and info["index"] == chosen_index

            if (
                chosen is not None
                and not selected
                and info["fits_people"]
                and info["free"]
            ):
                has_fewer_seats_than_selected = info["seats"] < chosen_seats
                same_seats_and_earlier_than_selected = (
                    info["seats"] == chosen_seats
                    and info["index"] < chosen_index
                )
            else:
                has_fewer_seats_than_selected = False
                same_seats_and_earlier_than_selected = False

            emit(
                "M-APP",
                "APP.ROOM.CONSIDERED",
                "c-1",
                level="INFO",
                req=["REQ-0003", "REQ-0004", "REQ-0005"],
                detail={
                    "request_id": request_id,
                    "room_id": info["room_id"],
                    "seats": info["seats"],
                    "order_index": info["index"],
                    "fits_people": info["fits_people"],
                    "strict_overlap_count": info["strict_overlap_count"],
                    "touching_count": info["touching_count"],
                    "free": info["free"],
                    "selected": selected,
                    "has_fewer_seats_than_selected": has_fewer_seats_than_selected,
                    "same_seats_and_earlier_than_selected": same_seats_and_earlier_than_selected,
                },
            )

        if not fits_any_room:
            decision = "rejected"
            reason = "too_big"
            room_id = None
            decision_reqs = ["REQ-0002"]
        elif not has_free_suitable:
            decision = "rejected"
            reason = "no_room"
            room_id = None
            decision_reqs = ["REQ-0005"]
        else:
            decision = "booked"
            reason = None
            room_id = chosen["room_id"]
            decision_reqs = ["REQ-0003", "REQ-0004"]

        strict_overlap_for_decision = (
            chosen["strict_overlap_count"] if chosen is not None else 0
        )

        emit(
            "M-APP",
            "APP.REQUEST.DECIDED",
            "c-1",
            level="INFO",
            req=decision_reqs,
            detail={
                "request_id": request_id,
                "start": start,
                "end": end,
                "people": people,
                "time_ordered": True,
                "fits_any_room": fits_any_room,
                "has_free_suitable": has_free_suitable,
                "decision": decision,
                "reason": reason,
                "room": room_id,
                "strict_overlap_count": strict_overlap_for_decision,
            },
        )

        if decision == "booked":
            bookings_by_room.setdefault(room_id, []).append(
                {
                    "request_id": request_id,
                    "start": start,
                    "end": end,
                }
            )
            result_bookings.append(
                {"id": request_id, "room": room_id, "reason": None}
            )
        else:
            result_bookings.append(
                {"id": request_id, "room": None, "reason": reason}
            )

    return {"bookings": result_bookings}

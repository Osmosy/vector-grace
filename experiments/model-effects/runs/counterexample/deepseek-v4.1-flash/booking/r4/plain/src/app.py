# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи booking</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes>APP.ASSIGNED APP.AUDITED APP.REJECTED</log-codes>
# </module-contract>
from src.log import emit


def solve(data: dict) -> dict:
    rooms = list(data.get("rooms", []))
    requests = list(data.get("requests", []))
    schedules = {index: [] for index in range(len(rooms))}
    result = []

    for position, request in enumerate(requests):
        request_id = request.get("id")
        case = request.get("case", request_id)
        start = request.get("start")
        end = request.get("end")
        people = request.get("people")
        corr = str(request_id) if request_id is not None else f"c-{position + 1}"

        if end <= start:
            invalid_kind = "end_lt_start" if end < start else "end_eq_start"
            emit(
                "M-APP",
                "APP.REJECTED",
                corr,
                level="INFO",
                req=["REQ-0001"],
                detail={
                    "case": case,
                    "reason": "bad_time",
                    "rule": "bad_time",
                    "invalid_kind": invalid_kind,
                    "time_valid": False,
                },
            )
            result.append({"id": request_id, "room": None, "reason": "bad_time"})
            continue

        capacity_candidates = []
        for index, room in enumerate(rooms):
            if room.get("seats", -1) >= people:
                capacity_candidates.append((index, room))

        if not capacity_candidates:
            emit(
                "M-APP",
                "APP.REJECTED",
                corr,
                level="INFO",
                req=["REQ-0002"],
                detail={
                    "case": case,
                    "reason": "too_big",
                    "rule": "too_big",
                    "time_valid": True,
                    "fits_capacity": False,
                    "suitable_rooms_count": 0,
                    "free_suitable_rooms_count": 0,
                },
            )
            result.append({"id": request_id, "room": None, "reason": "too_big"})
            continue

        free_suitable = []
        for index, room in capacity_candidates:
            occupied = False
            for booked_start, booked_end in schedules[index]:
                if booked_start < end and start < booked_end:
                    occupied = True
                    break
            if not occupied:
                free_suitable.append((index, room))

        if not free_suitable:
            emit(
                "M-APP",
                "APP.REJECTED",
                corr,
                level="INFO",
                req=["REQ-0005"],
                detail={
                    "case": case,
                    "reason": "no_room",
                    "rule": "no_room",
                    "time_valid": True,
                    "fits_capacity": True,
                    "suitable_rooms_count": len(capacity_candidates),
                    "free_suitable_rooms_count": 0,
                },
            )
            result.append({"id": request_id, "room": None, "reason": "no_room"})
            continue

        chosen_index, chosen_room = min(
            free_suitable,
            key=lambda item: (item[1].get("seats", 0), item[0]),
        )
        chosen_seats = chosen_room.get("seats", 0)
        minimum_seats = min(room.get("seats", 0) for _, room in free_suitable)

        tied_indices = [
            index
            for index, room in free_suitable
            if room.get("seats", 0) == minimum_seats
        ]
        earliest_tied_index = min(tied_indices)
        larger_free_candidates = sum(
            1
            for _, room in free_suitable
            if room.get("seats", 0) > chosen_seats
        )

        previous_ends = [
            booked_end
            for _, booked_end in schedules[chosen_index]
            if booked_end <= start
        ]
        if previous_ends:
            boundary_gap_hours = start - max(previous_ends)
            same_room_as_previous = True
        else:
            boundary_gap_hours = None
            same_room_as_previous = False

        emit(
            "M-APP",
            "APP.ASSIGNED",
            corr,
            level="INFO",
            req=["REQ-0003", "REQ-0004"],
            detail={
                "case": case,
                "room": chosen_room.get("id"),
                "time_valid": True,
                "fits_capacity": True,
                "overlap_count": 0,
                "selection_policy": "min_seats_then_index",
                "chosen_is_smallest": chosen_seats == minimum_seats,
                "larger_free_candidates": larger_free_candidates,
                "excess_seats_over_minimum": chosen_seats - minimum_seats,
                "tie_count": len(tied_indices),
                "selected_earliest_tie": chosen_index == earliest_tied_index,
                "index_gap_from_earliest": chosen_index - earliest_tied_index,
                "same_room_as_previous": same_room_as_previous,
                "boundary_gap_hours": boundary_gap_hours,
            },
        )

        schedules[chosen_index].append((start, end))
        result.append(
            {
                "id": request_id,
                "room": chosen_room.get("id"),
                "reason": None,
            }
        )

    overlaps_found = 0
    for intervals in schedules.values():
        for left in range(len(intervals)):
            for right in range(left + 1, len(intervals)):
                start_left, end_left = intervals[left]
                start_right, end_right = intervals[right]
                if start_left < end_right and start_right < end_left:
                    overlaps_found += 1

    emit(
        "M-APP",
        "APP.AUDITED",
        "audit",
        level="INFO",
        req=["REQ-0003"],
        detail={
            "scope": "per_room_schedule",
            "overlaps_found": overlaps_found,
        },
    )

    return {"bookings": result}

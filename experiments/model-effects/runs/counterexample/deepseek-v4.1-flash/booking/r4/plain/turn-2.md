<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 3548, "completion_tokens": 8985, "total_tokens": 12533, "prompt_tokens_details": {"cached_tokens": 768}, "completion_tokens_details": {"reasoning_tokens": 7050}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0058103, "allowance": 0.00348618, "tokens": {"input": 2780, "output": 8985, "reasoning": 7050, "cache_read": 768, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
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
>>>
<<<FILE scenario.json
[
  {
    "rooms": [
      {"id": "small", "seats": 4}
    ],
    "requests": [
      {"id": "end_lt_start", "start": 11, "end": 9, "people": 2},
      {"id": "end_eq_start", "start": 10, "end": 10, "people": 2},
      {"id": "bad_time_over_too_big", "start": 12, "end": 10, "people": 100}
    ]
  },
  {
    "rooms": [
      {"id": "small", "seats": 4}
    ],
    "requests": [
      {"id": "too_big_simple", "start": 9, "end": 10, "people": 5},
      {"id": "too_big_valid_time", "start": 11, "end": 12, "people": 9}
    ]
  },
  {
    "rooms": [
      {"id": "only", "seats": 4}
    ],
    "requests": [
      {"id": "touch_first", "start": 9, "end": 11, "people": 2},
      {"id": "touching_boundary", "start": 11, "end": 13, "people": 2}
    ]
  },
  {
    "rooms": [
      {"id": "large", "seats": 10},
      {"id": "medium", "seats": 6},
      {"id": "small", "seats": 4}
    ],
    "requests": [
      {"id": "smallest_free_room", "start": 9, "end": 10, "people": 3}
    ]
  },
  {
    "rooms": [
      {"id": "roomA", "seats": 8},
      {"id": "roomB", "seats": 5},
      {"id": "roomC", "seats": 5},
      {"id": "roomD", "seats": 8}
    ],
    "requests": [
      {"id": "seat_tie", "start": 9, "end": 10, "people": 4}
    ]
  },
  {
    "rooms": [
      {"id": "only", "seats": 4}
    ],
    "requests": [
      {"id": "occupy", "start": 9, "end": 11, "people": 2},
      {"id": "all_suitable_busy", "start": 10, "end": 12, "people": 3}
    ]
  }
]
>>>

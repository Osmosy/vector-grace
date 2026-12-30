<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 5614, "completion_tokens": 7555, "total_tokens": 13169, "prompt_tokens_details": {"cached_tokens": 768}, "completion_tokens_details": {"reasoning_tokens": 6352}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0052622, "allowance": 0.00315732, "tokens": {"input": 4846, "output": 7555, "reasoning": 6352, "cache_read": 768, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from src.log import emit


def solve(data: dict) -> dict:
    rooms = data.get("rooms", [])
    requests = data.get("requests", [])

    occupied = {i: [] for i in range(len(rooms))}
    result = []

    def has_adjacent(room_index, start, end):
        return any(
            booking["end"] == start or booking["start"] == end
            for booking in occupied[room_index]
        )

    for index, request in enumerate(requests):
        request_id = request.get("id")
        start = request.get("start")
        end = request.get("end")
        people = request.get("people")

        bad_time = end <= start
        fits_any_room = any(room.get("seats", 0) >= people for room in rooms)

        free_candidates = []
        if not bad_time and fits_any_room:
            for room_index, room in enumerate(rooms):
                if room.get("seats", 0) < people:
                    continue

                is_free = all(
                    end <= booking["start"] or start >= booking["end"]
                    for booking in occupied[room_index]
                )
                if is_free:
                    free_candidates.append(room_index)

        free_fitting_count = len(free_candidates)
        adjacent_candidate_exists = any(
            has_adjacent(room_index, start, end)
            for room_index in free_candidates
        )

        outcome = "rejected"
        reason = None
        room_id = None
        selected_free_capacity = False
        smaller_free_room_exists = False
        earlier_same_seats_room_exists = False
        adjacent_existing = False
        overlap_before = False

        if bad_time:
            reason = "bad_time"
            requirements = ["REQ-0001"]
        elif not fits_any_room:
            reason = "too_big"
            requirements = ["REQ-0002"]
        elif free_fitting_count == 0:
            reason = "no_room"
            requirements = ["REQ-0005"]
        else:
            chosen_index = min(
                free_candidates,
                key=lambda room_index: (
                    rooms[room_index].get("seats", 0),
                    room_index,
                ),
            )
            chosen_seats = rooms[chosen_index].get("seats", 0)

            smaller_free_room_exists = any(
                rooms[room_index].get("seats", 0) < chosen_seats
                for room_index in free_candidates
            )
            earlier_same_seats_room_exists = any(
                rooms[room_index].get("seats", 0) == chosen_seats
                and room_index < chosen_index
                for room_index in free_candidates
            )
            adjacent_existing = has_adjacent(chosen_index, start, end)

            selected_free_capacity = True
            outcome = "booked"
            room_id = rooms[chosen_index].get("id")
            requirements = ["REQ-0003", "REQ-0004"]

            occupied[chosen_index].append({"start": start, "end": end})

        result.append(
            {
                "id": request_id,
                "room": room_id,
                "reason": reason,
            }
        )

        emit(
            "M-APP",
            "APP.DECISION",
            f"c-{index + 1}",
            level="INFO",
            req=requirements,
            detail={
                "request": request_id,
                "outcome": outcome,
                "reason": reason,
                "bad_time": bad_time,
                "fits_any_room": fits_any_room,
                "free_fitting_count": free_fitting_count,
                "adjacent_candidate_exists": adjacent_candidate_exists,
                "selected_free_capacity": selected_free_capacity,
                "smaller_free_room_exists": smaller_free_room_exists,
                "earlier_same_seats_room_exists": earlier_same_seats_room_exists,
                "adjacent_existing": adjacent_existing,
                "overlap_before": overlap_before,
            },
        )

    return {"bookings": result}
>>>
<<<FILE scenario.json
[
  {
    "rooms": [
      {"id": "small", "seats": 2},
      {"id": "medium", "seats": 4},
      {"id": "medium2", "seats": 4},
      {"id": "large", "seats": 6}
    ],
    "requests": [
      {"id": "r1", "start": 9, "end": 11, "people": 3},
      {"id": "r2", "start": 11, "end": 13, "people": 3},
      {"id": "r3", "start": 9, "end": 11, "people": 3},
      {"id": "r4", "start": 9, "end": 11, "people": 5},
      {"id": "r5", "start": 10, "end": 12, "people": 3},
      {"id": "r6", "start": 14, "end": 14, "people": 3},
      {"id": "r7", "start": 15, "end": 16, "people": 99},
      {"id": "r8", "start": 15, "end": 14, "people": 99}
    ]
  }
]
>>>

<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 3325, "completion_tokens": 5339, "total_tokens": 8664, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 768, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 3677, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00358925, "allowance": 0.00215355, "tokens": {"input": 2557, "output": 5339, "reasoning": 3677, "cache_read": 768, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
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
>>>
<<<FILE scenario.json
[
  {
    "rooms": [
      {"id": "tiny", "seats": 2},
      {"id": "smallA", "seats": 4},
      {"id": "smallB", "seats": 4},
      {"id": "medium", "seats": 6},
      {"id": "large", "seats": 10}
    ],
    "requests": [
      {"id": "r1", "start": 10, "end": 10, "people": 1},
      {"id": "r2", "start": 9, "end": 10, "people": 99},
      {"id": "r3", "start": 9, "end": 11, "people": 3},
      {"id": "r4", "start": 12, "end": 14, "people": 10},
      {"id": "r5", "start": 13, "end": 14, "people": 10},
      {"id": "r6", "start": 14, "end": 15, "people": 10}
    ]
  }
]
>>>

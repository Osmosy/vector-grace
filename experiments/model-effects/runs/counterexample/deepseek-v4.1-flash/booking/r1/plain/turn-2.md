<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 3413, "completion_tokens": 5469, "total_tokens": 8882, "prompt_tokens_details": {"cached_tokens": 768}, "completion_tokens_details": {"reasoning_tokens": 4085}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00368045, "allowance": 0.00220827, "tokens": {"input": 2645, "output": 5469, "reasoning": 4085, "cache_read": 768, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from src.log import emit


def solve(data: dict) -> dict:
    rooms = data.get("rooms", [])
    requests = data.get("requests", [])

    room_bookings = {room["id"]: [] for room in rooms}
    bookings = []

    for request in requests:
        request_id = request["id"]
        start = request["start"]
        end = request["end"]
        people = request["people"]

        end_lte_start = end <= start

        fitting_entries = [
            (index, room)
            for index, room in enumerate(rooms)
            if room["seats"] >= people
        ]
        over_capacity = len(fitting_entries) == 0

        if end_lte_start:
            emit(
                "M-APP",
                "APP.REQUEST.REJECTED",
                "c-1",
                level="INFO",
                req=["REQ-0001"],
                detail={
                    "rule": "REQ-0001",
                    "reason": "bad_time",
                    "end_lte_start": True,
                    "over_capacity": over_capacity,
                },
            )
            bookings.append(
                {"id": request_id, "room": None, "reason": "bad_time"}
            )
            continue

        if over_capacity:
            emit(
                "M-APP",
                "APP.REQUEST.REJECTED",
                "c-1",
                level="INFO",
                req=["REQ-0002"],
                detail={
                    "rule": "REQ-0002",
                    "reason": "too_big",
                    "end_lte_start": False,
                    "over_capacity": True,
                    "fitting_room_count": 0,
                },
            )
            bookings.append(
                {"id": request_id, "room": None, "reason": "too_big"}
            )
            continue

        free_entries = []
        for index, room in fitting_entries:
            occupied = room_bookings[room["id"]]
            has_overlap = any(
                start < booking_end and booking_start < end
                for booking_start, booking_end, _ in occupied
            )
            if not has_overlap:
                free_entries.append((index, room))

        if not free_entries:
            emit(
                "M-APP",
                "APP.REQUEST.REJECTED",
                "c-1",
                level="INFO",
                req=["REQ-0005"],
                detail={
                    "rule": "REQ-0005",
                    "reason": "no_room",
                    "end_lte_start": False,
                    "over_capacity": False,
                    "fitting_room_count": len(fitting_entries),
                    "free_fitting_count": 0,
                },
            )
            bookings.append(
                {"id": request_id, "room": None, "reason": "no_room"}
            )
            continue

        selected_index, selected_room = min(
            free_entries,
            key=lambda entry: (entry[1]["seats"], entry[0]),
        )
        selected_seats = selected_room["seats"]

        smaller_free_fitting_exists = any(
            room["seats"] < selected_seats for _, room in free_entries
        )
        equal_capacity_free_exists = any(
            room["id"] != selected_room["id"] and room["seats"] == selected_seats
            for _, room in free_entries
        )
        earlier_equal_capacity_free_exists = any(
            index < selected_index and room["seats"] == selected_seats
            for index, room in free_entries
        )

        occupied = room_bookings[selected_room["id"]]
        overlap_count = sum(
            1
            for booking_start, booking_end, _ in occupied
            if start < booking_end and booking_start < end
        )
        touching_same_room = any(
            booking_end == start or end == booking_start
            for booking_start, booking_end, _ in occupied
        )

        emit(
            "M-APP",
            "APP.ROOM.SELECTED",
            "c-1",
            level="INFO",
            req=["REQ-0004"],
            detail={
                "room": selected_room["id"],
                "seats": selected_seats,
                "smaller_free_fitting_exists": smaller_free_fitting_exists,
                "equal_capacity_free_exists": equal_capacity_free_exists,
                "earlier_equal_capacity_free_exists": earlier_equal_capacity_free_exists,
            },
        )

        emit(
            "M-APP",
            "APP.BOOKING.ASSIGNED",
            "c-1",
            level="INFO",
            req=["REQ-0003", "REQ-0004"],
            detail={
                "room": selected_room["id"],
                "seats": selected_seats,
                "end_lte_start": False,
                "over_capacity": False,
                "overlap_count": overlap_count,
                "touching_same_room": touching_same_room,
            },
        )

        occupied.append((start, end, request_id))
        bookings.append(
            {"id": request_id, "room": selected_room["id"], "reason": None}
        )

    return {"bookings": bookings}
>>>
<<<FILE scenario.json
[
  {
    "rooms": [
      {"id": "small-1", "seats": 4},
      {"id": "small-2", "seats": 4},
      {"id": "medium", "seats": 6},
      {"id": "large", "seats": 8}
    ],
    "requests": [
      {"id": "bad-time", "start": 10, "end": 10, "people": 3},
      {"id": "too-big", "start": 9, "end": 10, "people": 9},
      {"id": "first-small", "start": 9, "end": 11, "people": 3},
      {"id": "touching", "start": 11, "end": 12, "people": 3},
      {"id": "occupy-large", "start": 14, "end": 16, "people": 7},
      {"id": "blocked", "start": 15, "end": 17, "people": 7}
    ]
  }
]
>>>

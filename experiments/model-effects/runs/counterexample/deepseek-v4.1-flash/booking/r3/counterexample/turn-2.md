<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 4490, "completion_tokens": 7258, "total_tokens": 11748, "prompt_tokens_details": {"cached_tokens": 768}, "completion_tokens_details": {"reasoning_tokens": 5931}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0049154, "allowance": 0.00294924, "tokens": {"input": 3722, "output": 7258, "reasoning": 5931, "cache_read": 768, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from src.log import emit


def _overlaps(start_a, end_a, start_b, end_b):
    return start_a < end_b and start_b < end_a


def solve(data: dict) -> dict:
    rooms = data.get("rooms", [])
    requests = data.get("requests", [])
    occupancy = {room["id"]: [] for room in rooms}
    bookings = []

    for request in requests:
        request_id = request["id"]
        start = request["start"]
        end = request["end"]
        people = request["people"]

        if end <= start:
            emit(
                "M-APP",
                "APP.REJECTED",
                "c-1",
                level="WARNING",
                req=["REQ-0001"],
                detail={
                    "id": request_id,
                    "bad_time": True,
                    "reason": "bad_time",
                },
            )
            bookings.append(
                {"id": request_id, "room": None, "reason": "bad_time"}
            )
            continue

        suitable = [
            (index, room)
            for index, room in enumerate(rooms)
            if room["seats"] >= people
        ]

        if not suitable:
            emit(
                "M-APP",
                "APP.REJECTED",
                "c-1",
                level="WARNING",
                req=["REQ-0002"],
                detail={
                    "id": request_id,
                    "bad_time": False,
                    "too_big": True,
                    "reason": "too_big",
                },
            )
            bookings.append(
                {"id": request_id, "room": None, "reason": "too_big"}
            )
            continue

        free = []
        for index, room in suitable:
            busy = any(
                _overlaps(start, end, occupied_start, occupied_end)
                for occupied_start, occupied_end in occupancy[room["id"]]
            )
            if not busy:
                free.append((index, room))

        if not free:
            emit(
                "M-APP",
                "APP.REJECTED",
                "c-1",
                level="WARNING",
                req=["REQ-0005"],
                detail={
                    "id": request_id,
                    "bad_time": False,
                    "too_big": False,
                    "all_suitable_busy": True,
                    "free_suitable_exists": False,
                    "reason": "no_room",
                },
            )
            bookings.append(
                {"id": request_id, "room": None, "reason": "no_room"}
            )
            continue

        chosen_index, chosen = min(
            free,
            key=lambda item: (item[1]["seats"], item[0]),
        )

        minimum_seats = min(room["seats"] for _, room in free)
        smallest_seats_violated = chosen["seats"] != minimum_seats

        earliest_minimum_index = min(
            index
            for index, room in free
            if room["seats"] == minimum_seats
        )
        tie_order_violated = chosen_index != earliest_minimum_index

        adjacent_free_candidate = any(
            any(
                occupied_end == start
                for _, occupied_end in occupancy[room["id"]]
            )
            for _, room in free
        )

        overlap_with_existing = any(
            _overlaps(start, end, occupied_start, occupied_end)
            for occupied_start, occupied_end in occupancy[chosen["id"]]
        )

        occupancy[chosen["id"]].append((start, end))

        emit(
            "M-APP",
            "APP.BOOKED",
            "c-1",
            level="INFO",
            req=["REQ-0003", "REQ-0004", "REQ-0005"],
            detail={
                "id": request_id,
                "room": chosen["id"],
                "chosen_seats": chosen["seats"],
                "overlap_with_existing": overlap_with_existing,
                "adjacent_free_candidate": adjacent_free_candidate,
                "smallest_seats_violated": smallest_seats_violated,
                "tie_order_violated": tie_order_violated,
                "free_suitable_exists": True,
            },
        )

        bookings.append(
            {"id": request_id, "room": chosen["id"], "reason": None}
        )

    return {"bookings": bookings}
>>>

<<<FILE scenario.json
[
  {
    "rooms": [
      {
        "id": "small",
        "seats": 4
      }
    ],
    "requests": [
      {
        "id": "r-bad-time",
        "start": 11,
        "end": 11,
        "people": 2
      },
      {
        "id": "r-too-big",
        "start": 9,
        "end": 10,
        "people": 5
      }
    ]
  },
  {
    "rooms": [
      {
        "id": "small-a",
        "seats": 4
      },
      {
        "id": "small-b",
        "seats": 4
      },
      {
        "id": "large",
        "seats": 6
      }
    ],
    "requests": [
      {
        "id": "r-first",
        "start": 9,
        "end": 10,
        "people": 3
      },
      {
        "id": "r-second",
        "start": 9,
        "end": 10,
        "people": 3
      },
      {
        "id": "r-large",
        "start": 9,
        "end": 10,
        "people": 5
      },
      {
        "id": "r-no-room",
        "start": 9.5,
        "end": 10.5,
        "people": 3
      },
      {
        "id": "r-adjacent",
        "start": 10,
        "end": 11,
        "people": 3
      }
    ]
  }
]
>>>

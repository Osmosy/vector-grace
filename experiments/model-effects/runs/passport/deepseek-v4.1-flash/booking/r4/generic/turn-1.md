<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 509, "completion_tokens": 2651, "total_tokens": 3160, "cached_tokens": 256, "prompt_cache_hit_tokens": 256, "prompt_cache_miss_tokens": 253, "prompt_tokens_details": {"cached_tokens": 256}, "completion_tokens_details": {"reasoning_tokens": 2108}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00162932, "allowance": 0.00097759, "tokens": {"input": 253, "output": 2651, "reasoning": 2108, "cache_read": 256, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from bisect import bisect_left


def solve(data: dict) -> dict:
    rooms = data.get("rooms", [])
    requests = data.get("requests", [])

    # Room indices ordered by seats, then by their position in the input list.
    room_order = sorted(
        range(len(rooms)),
        key=lambda index: (rooms[index]["seats"], index),
    )

    # Sorted non-overlapping intervals for each room, indexed as in `rooms`.
    schedules = [[] for _ in rooms]
    bookings = []

    for request in requests:
        request_id = request["id"]
        start = request["start"]
        end = request["end"]
        people = request["people"]

        # REQ-0001: invalid time interval.
        if end <= start:
            bookings.append({
                "id": request_id,
                "room": None,
                "reason": "bad_time",
            })
            continue

        has_suitable_room = False
        assigned_room_id = None

        for room_index in room_order:
            room = rooms[room_index]
            if room["seats"] < people:
                continue

            has_suitable_room = True
            intervals = schedules[room_index]
            position = bisect_left(intervals, (start, end))

            previous_overlaps = (
                position > 0 and intervals[position - 1][1] > start
            )
            next_overlaps = (
                position < len(intervals)
                and intervals[position][0] < end
            )

            if previous_overlaps or next_overlaps:
                continue

            # REQ-0003, REQ-0004: first available suitable room in priority order.
            intervals.insert(position, (start, end))
            assigned_room_id = room["id"]
            break

        if assigned_room_id is not None:
            bookings.append({
                "id": request_id,
                "room": assigned_room_id,
                "reason": None,
            })
        elif not has_suitable_room:
            # REQ-0002: no room has enough seats.
            bookings.append({
                "id": request_id,
                "room": None,
                "reason": "too_big",
            })
        else:
            # REQ-0005: suitable rooms exist, but all are occupied.
            bookings.append({
                "id": request_id,
                "room": None,
                "reason": "no_room",
            })

    return {"bookings": bookings}
>>>

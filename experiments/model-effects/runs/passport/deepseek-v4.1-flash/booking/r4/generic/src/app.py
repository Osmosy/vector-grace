# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи booking</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes></log-codes>
# </module-contract>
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

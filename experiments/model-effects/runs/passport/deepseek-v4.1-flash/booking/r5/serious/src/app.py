# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи booking</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes></log-codes>
# </module-contract>
def _overlaps(start_a: int, end_a: int, start_b: int, end_b: int) -> bool:
    return start_a < end_b and start_b < end_a


def solve(data: dict) -> dict:
    rooms = data["rooms"]
    requests = data["requests"]

    occupied = [[] for _ in rooms]
    bookings = []

    for request in requests:
        request_id = request["id"]
        start = request["start"]
        end = request["end"]
        people = request["people"]

        if end <= start:
            bookings.append({
                "id": request_id,
                "room": None,
                "reason": "bad_time",
            })
            continue

        suitable = [
            index
            for index, room in enumerate(rooms)
            if room["seats"] >= people
        ]

        if not suitable:
            bookings.append({
                "id": request_id,
                "room": None,
                "reason": "too_big",
            })
            continue

        suitable.sort(key=lambda index: (rooms[index]["seats"], index))

        chosen = None
        for index in suitable:
            is_free = all(
                not _overlaps(start, end, busy_start, busy_end)
                for busy_start, busy_end in occupied[index]
            )
            if is_free:
                chosen = index
                break

        if chosen is None:
            bookings.append({
                "id": request_id,
                "room": None,
                "reason": "no_room",
            })
            continue

        occupied[chosen].append((start, end))
        bookings.append({
            "id": request_id,
            "room": rooms[chosen]["id"],
            "reason": None,
        })

    return {"bookings": bookings}

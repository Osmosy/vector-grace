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

        free = []
        for index in suitable:
            has_overlap = any(
                start < booked_end and booked_start < end
                for booked_start, booked_end in occupied[index]
            )
            if not has_overlap:
                free.append(index)

        if not free:
            bookings.append({
                "id": request_id,
                "room": None,
                "reason": "no_room",
            })
            continue

        selected = min(
            free,
            key=lambda index: (rooms[index]["seats"], index),
        )

        occupied[selected].append((start, end))
        bookings.append({
            "id": request_id,
            "room": rooms[selected]["id"],
            "reason": None,
        })

    return {"bookings": bookings}

def solve(data: dict) -> dict:
    rooms = data.get("rooms") or []
    requests = data.get("requests") or []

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

        chosen_index = None
        for index in suitable:
            is_free = all(
                end <= booked_start or booked_end <= start
                for booked_start, booked_end in occupied[index]
            )
            if is_free:
                chosen_index = index
                break

        if chosen_index is None:
            bookings.append({
                "id": request_id,
                "room": None,
                "reason": "no_room",
            })
            continue

        occupied[chosen_index].append((start, end))
        bookings.append({
            "id": request_id,
            "room": rooms[chosen_index]["id"],
            "reason": None,
        })

    return {"bookings": bookings}

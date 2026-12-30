<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 509, "completion_tokens": 1305, "total_tokens": 1814, "prompt_tokens_details": {"cached_tokens": 256}, "completion_tokens_details": {"reasoning_tokens": 773}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00082172, "allowance": 0.00049303, "tokens": {"input": 253, "output": 1305, "reasoning": 773, "cache_read": 256, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
def solve(data: dict) -> dict:
    """Распределяет заявки по переговорным в порядке их поступления."""
    rooms = data["rooms"]
    requests = data["requests"]

    # Занятые интервалы храним по индексу комнаты, чтобы корректно
    # обрабатывать даже потенциально повторяющиеся идентификаторы.
    occupied = [[] for _ in rooms]
    bookings = []

    for request in requests:
        request_id = request["id"]
        start = request["start"]
        end = request["end"]
        people = request["people"]

        # REQ-0001
        if end <= start:
            bookings.append({
                "id": request_id,
                "room": None,
                "reason": "bad_time",
            })
            continue

        # REQ-0002: подходящей считается любая комната по числу мест,
        # независимо от её занятости.
        fitting = [
            (room["seats"], index, room)
            for index, room in enumerate(rooms)
            if room["seats"] >= people
        ]

        if not fitting:
            bookings.append({
                "id": request_id,
                "room": None,
                "reason": "too_big",
            })
            continue

        # REQ-0004: сначала по числу мест, затем по порядку в исходном списке.
        fitting.sort(key=lambda item: (item[0], item[1]))

        selected = None
        for _, room_index, room in fitting:
            is_free = True
            for busy_start, busy_end in occupied[room_index]:
                # Интервалы не пересекаются, если один заканчивается
                # не позже начала другого. Встык разрешён.
                if start < busy_end and busy_start < end:
                    is_free = False
                    break

            if is_free:
                selected = (room_index, room)
                break

        # REQ-0005
        if selected is None:
            bookings.append({
                "id": request_id,
                "room": None,
                "reason": "no_room",
            })
            continue

        room_index, room = selected
        occupied[room_index].append((start, end))
        bookings.append({
            "id": request_id,
            "room": room["id"],
            "reason": None,
        })

    return {"bookings": bookings}
>>>

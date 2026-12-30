<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 2812, "completion_tokens": 1521, "total_tokens": 4333, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 47}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0011823, "allowance": 0.0011823, "tokens": {"input": 2812, "output": 1521, "reasoning": 47, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
def solve(data: dict) -> dict:
    from src.log import emit

    rooms = data.get("rooms", [])
    bookings = []

    for req in data.get("requests", []):
        rid = req.get("id")
        start = req.get("start")
        end = req.get("end")
        people = req.get("people")

        emit("M-APP", "APP.REQUEST", "c-1", level="INFO", req=["REQ-0001"],
             detail={"id": rid, "start": start, "end": end, "people": people})

        # REQ-0001
        if end is None or start is None or end <= start:
            emit("M-APP", "APP.REJECT", "c-1", level="INFO", req=["REQ-0001"],
                 detail={"id": rid, "reason": "bad_time"})
            bookings.append({"id": rid, "room": None, "reason": "bad_time"})
            continue

        # REQ-0002
        max_seats = max((r.get("seats", 0) for r in rooms), default=0)
        fits = bool(rooms) and people <= max_seats
        emit("M-APP", "APP.CAPACITY", "c-1", level="INFO", req=["REQ-0002"],
             detail={"id": rid, "people": people, "max_seats": max_seats, "fits": fits})
        if not fits:
            emit("M-APP", "APP.REJECT", "c-1", level="INFO", req=["REQ-0002"],
                 detail={"id": rid, "reason": "too_big"})
            bookings.append({"id": rid, "room": None, "reason": "too_big"})
            continue

        # REQ-0003: подходящие и свободные комнаты
        suitable = []
        for idx, room in enumerate(rooms):
            if room.get("seats", 0) >= people:
                suitable.append((idx, room))
        free = []
        for idx, room in suitable:
            overlap = False
            for b in bookings:
                if b.get("room") != room.get("id"):
                    continue
                if start < b["end"] and b["start"] < end:
                    overlap = True
                    emit("M-APP", "APP.OVERLAP", "c-1", level="INFO", req=["REQ-0003"],
                         detail={"id": rid, "room": room.get("id"),
                                 "busy_start": b["start"], "busy_end": b["end"]})
                    break
            if not overlap:
                free.append((idx, room))

        emit("M-APP", "APP.CANDIDATES", "c-1", level="INFO", req=["REQ-0005"],
             detail={"id": rid, "suitable": len(suitable), "free": len(free)})

        if not free:
            emit("M-APP", "APP.REJECT", "c-1", level="INFO", req=["REQ-0005"],
                 detail={"id": rid, "reason": "no_room"})
            bookings.append({"id": rid, "room": None, "reason": "no_room"})
            continue

        # REQ-0004: минимум по seats, при равенстве — меньший индекс
        best_idx, best = free[0]
        for idx, room in free:
            if room.get("seats", 0) < best.get("seats", 0):
                best_idx, best = idx, room
        minimal = all(
            best.get("seats", 0) <= room.get("seats", 0) for _, room in free
        ) and all(
            best.get("seats", 0) != room.get("seats", 0) or best_idx <= idx
            for idx, room in free
        )
        for idx, room in free:
            if (idx, room) != (best_idx, best) and room.get("seats", 0) > best.get("seats", 0):
                emit("M-APP", "APP.SKIP", "c-1", level="INFO", req=["REQ-0004"],
                     detail={"id": rid, "room": room.get("id"), "seats": room.get("seats"),
                             "why": "larger_free_available"})
        emit("M-APP", "APP.SELECT", "c-1", level="INFO", req=["REQ-0004"],
             detail={"id": rid, "room": best.get("id"), "seats": best.get("seats"),
                     "minimal": minimal})
        emit("M-APP", "APP.BOOK", "c-1", level="INFO", req=["REQ-0003"],
             detail={"id": rid, "room": best.get("id"), "seats": best.get("seats"),
                     "start": start, "end": end})
        bookings.append({"id": rid, "room": best.get("id"), "reason": None,
                         "start": start, "end": end})

    result = [{"id": b["id"], "room": b["room"], "reason": b["reason"]} for b in bookings]
    return {"bookings": result}
>>>

<<<FILE scenario.json
[
  {
    "rooms": [{"id": "small", "seats": 4}],
    "requests": [{"id": "r1", "start": 11, "end": 9, "people": 3}]
  },
  {
    "rooms": [{"id": "small", "seats": 4}],
    "requests": [{"id": "r1", "start": 9, "end": 11, "people": 10}]
  },
  {
    "rooms": [{"id": "small", "seats": 4}],
    "requests": [
      {"id": "r1", "start": 9, "end": 11, "people": 3},
      {"id": "r2", "start": 11, "end": 13, "people": 3}
    ]
  },
  {
    "rooms": [
      {"id": "small", "seats": 4},
      {"id": "large", "seats": 10}
    ],
    "requests": [{"id": "r1", "start": 9, "end": 11, "people": 3}]
  },
  {
    "rooms": [{"id": "small", "seats": 4}],
    "requests": [
      {"id": "r1", "start": 9, "end": 11, "people": 3},
      {"id": "r2", "start": 10, "end": 12, "people": 3}
    ]
  }
]
>>>

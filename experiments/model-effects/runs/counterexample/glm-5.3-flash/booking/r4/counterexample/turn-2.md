<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 2898, "completion_tokens": 1353, "total_tokens": 4251, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 302}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0011112, "allowance": 0.0011112, "tokens": {"input": 2898, "output": 1353, "reasoning": 302, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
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
        emit("M-APP", "APP.REQUEST.RECEIVED", "c-1", level="INFO",
             req=["REQ-0001", "REQ-0002", "REQ-0003", "REQ-0004", "REQ-0005"],
             detail={"request_id": rid, "start": start, "end": end, "people": people})

        if end is None or start is None or end <= start:
            emit("M-APP", "APP.REQUEST.REJECTED", "c-1", level="INFO",
                 req=["REQ-0001"],
                 detail={"request_id": rid, "reason": "bad_time"})
            bookings.append({"id": rid, "room": None, "reason": "bad_time"})
            continue

        fitting = [r for r in rooms if r.get("seats", 0) >= people]
        if not fitting:
            emit("M-APP", "APP.REQUEST.REJECTED", "c-1", level="INFO",
                 req=["REQ-0002"],
                 detail={"request_id": rid, "reason": "too_big"})
            bookings.append({"id": rid, "room": None, "reason": "too_big"})
            continue

        free = []
        for r in fitting:
            occupied = any(
                b["room"] == r["id"] and b["start"] < end and start < b["end"]
                for b in bookings if b["room"] is not None
            )
            if not occupied:
                free.append(r)

        if not free:
            emit("M-APP", "APP.REQUEST.REJECTED", "c-1", level="INFO",
                 req=["REQ-0005"],
                 detail={"request_id": rid, "reason": "no_room"})
            bookings.append({"id": rid, "room": None, "reason": "no_room"})
            continue

        best = min(free, key=lambda r: (r.get("seats", 0), rooms.index(r)))
        emit("M-APP", "APP.ROOM.SELECTED", "c-1", level="INFO",
             req=["REQ-0004"],
             detail={"request_id": rid, "candidates": len(free), "room": best["id"]})
        emit("M-APP", "APP.BOOKED", "c-1", level="INFO",
             req=["REQ-0003", "REQ-0004", "REQ-0005"],
             detail={"request_id": rid, "room": best["id"], "start": start, "end": end})
        bookings.append({"id": rid, "room": best["id"], "reason": None})

    return {"bookings": bookings}
>>>

<<<FILE scenario.json
[
  {
    "rooms": [{"id": "small", "seats": 4}],
    "requests": [{"id": "bad", "start": 11, "end": 9, "people": 3}]
  },
  {
    "rooms": [{"id": "big", "seats": 10}],
    "requests": [{"id": "huge", "start": 9, "end": 10, "people": 100}]
  },
  {
    "rooms": [{"id": "small", "seats": 4}],
    "requests": [
      {"id": "a", "start": 9, "end": 11, "people": 3},
      {"id": "b", "start": 10, "end": 12, "people": 3}
    ]
  },
  {
    "rooms": [{"id": "small", "seats": 4}],
    "requests": [
      {"id": "a", "start": 9, "end": 11, "people": 3},
      {"id": "b", "start": 11, "end": 13, "people": 3}
    ]
  },
  {
    "rooms": [{"id": "small", "seats": 4}, {"id": "big", "seats": 10}],
    "requests": [{"id": "r", "start": 9, "end": 11, "people": 3}]
  },
  {
    "rooms": [{"id": "small", "seats": 4}],
    "requests": [
      {"id": "a", "start": 9, "end": 11, "people": 3},
      {"id": "b", "start": 9, "end": 10, "people": 3}
    ]
  }
]
>>>

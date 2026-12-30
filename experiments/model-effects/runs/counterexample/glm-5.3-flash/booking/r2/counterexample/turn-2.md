<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 2624, "completion_tokens": 976, "total_tokens": 3600, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 61}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0008816, "allowance": 0.0008816, "tokens": {"input": 2624, "output": 976, "reasoning": 61, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from src.log import emit


def solve(data: dict) -> dict:
    rooms = data.get("rooms", [])
    bookings = []

    for req in data.get("requests", []):
        rid = req.get("id")
        start = req.get("start")
        end = req.get("end")
        people = req.get("people", 0)
        emit("M-APP", "APP.REQUEST", "c-1", level="INFO", req=["REQ-0001"],
             detail={"id": rid, "start": start, "end": end, "people": people})

        if end is None or start is None or end <= start:
            emit("M-APP", "APP.REJECT", "c-1", level="INFO", req=["REQ-0001"],
                 detail={"id": rid, "reason": "bad_time"})
            bookings.append({"id": rid, "room": None, "reason": "bad_time"})
            continue

        fitting = [r for r in rooms if r.get("seats", 0) >= people]
        if not fitting:
            emit("M-APP", "APP.REJECT", "c-1", level="INFO", req=["REQ-0002"],
                 detail={"id": rid, "reason": "too_big"})
            bookings.append({"id": rid, "room": None, "reason": "too_big"})
            continue

        free = []
        for r in fitting:
            busy = any(
                b["room"] == r["id"] and b["start"] < end and start < b["end"]
                for b in bookings
                if b.get("room") is not None
            )
            if not busy:
                free.append(r)

        if not free:
            emit("M-APP", "APP.REJECT", "c-1", level="INFO", req=["REQ-0003", "REQ-0005"],
                 detail={"id": rid, "reason": "no_room"})
            bookings.append({"id": rid, "room": None, "reason": "no_room"})
            continue

        chosen = min(free, key=lambda r: (r.get("seats", 0), rooms.index(r)))
        emit("M-APP", "APP.BOOK", "c-1", level="INFO", req=["REQ-0003", "REQ-0004"],
             detail={"id": rid, "room": chosen["id"], "seats": chosen.get("seats", 0),
                     "start": start, "end": end})
        bookings.append({"id": rid, "room": chosen["id"], "reason": None,
                         "start": start, "end": end})

    return {"bookings": [
        {"id": b["id"], "room": b["room"], "reason": b.get("reason")}
        for b in bookings
    ]}
>>>

<<<FILE scenario.json
[
  {"rooms": [{"id": "small", "seats": 4}], "requests": [{"id": "r_bad", "start": 11, "end": 9, "people": 2}]},
  {"rooms": [{"id": "small", "seats": 4}], "requests": [{"id": "r_big", "start": 9, "end": 11, "people": 10}]},
  {"rooms": [{"id": "small", "seats": 4}], "requests": [{"id": "r_a", "start": 9, "end": 11, "people": 2}, {"id": "r_b", "start": 10, "end": 12, "people": 2}]},
  {"rooms": [{"id": "big", "seats": 8}, {"id": "small", "seats": 4}], "requests": [{"id": "r_fit", "start": 9, "end": 11, "people": 3}]},
  {"rooms": [{"id": "small", "seats": 4}], "requests": [{"id": "r_first", "start": 9, "end": 11, "people": 2}, {"id": "r_second", "start": 10, "end": 12, "people": 2}]}
]
>>>

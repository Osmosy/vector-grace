<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 1966, "completion_tokens": 986, "total_tokens": 2952, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 41}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0007879, "allowance": 0.0007879, "tokens": {"input": 1966, "output": 986, "reasoning": 41, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from src.log import emit


def solve(data: dict) -> dict:
    rooms = data.get("rooms", [])
    bookings = []

    for req in data.get("requests", []):
        rid = req["id"]
        start, end, people = req["start"], req["end"], req["people"]

        if end <= start:
            emit("M-APP", "APP.REJECT", "c-1", level="INFO", req=["REQ-0001"],
                 detail={"request": rid, "reason": "bad_time"})
            bookings.append({"id": rid, "room": None, "reason": "bad_time"})
            continue

        fitting = [r for r in rooms if r["seats"] >= people]
        if not fitting:
            emit("M-APP", "APP.REJECT", "c-1", level="INFO", req=["REQ-0002"],
                 detail={"request": rid, "reason": "too_big"})
            bookings.append({"id": rid, "room": None, "reason": "too_big"})
            continue

        free = []
        for r in fitting:
            if all(b["room"] != r["id"] or b["end"] <= start or end <= b["start"]
                   for b in bookings if b["room"] is not None):
                free.append(r)

        emit("M-APP", "APP.CANDIDATES", "c-1", level="INFO",
             req=["REQ-0004", "REQ-0005"],
             detail={"request": rid, "count": len(free),
                     "rooms": [r["id"] for r in free]})

        if not free:
            emit("M-APP", "APP.REJECT", "c-1", level="INFO", req=["REQ-0005"],
                 detail={"request": rid, "reason": "no_room"})
            bookings.append({"id": rid, "room": None, "reason": "no_room"})
            continue

        chosen = min(free, key=lambda r: (r["seats"], rooms.index(r)))
        emit("M-APP", "APP.BOOK", "c-1", level="INFO", req=["REQ-0003", "REQ-0004"],
             detail={"request": rid, "room": chosen["id"],
                     "seats": chosen["seats"], "start": start, "end": end})
        bookings.append({"id": rid, "room": chosen["id"], "reason": None})

    return {"bookings": bookings}
>>>

<<<FILE scenario.json
[
  {
    "rooms": [{"id": "roomA", "seats": 6}],
    "requests": [
      {"id": "r_bad", "start": 11, "end": 9, "people": 2},
      {"id": "r_huge", "start": 9, "end": 10, "people": 50}
    ]
  },
  {
    "rooms": [{"id": "roomA", "seats": 6}],
    "requests": [
      {"id": "r_a", "start": 9, "end": 11, "people": 2},
      {"id": "r_b", "start": 10, "end": 12, "people": 2}
    ]
  },
  {
    "rooms": [{"id": "roomA", "seats": 6}],
    "requests": [
      {"id": "r_a", "start": 9, "end": 11, "people": 2},
      {"id": "r_b", "start": 11, "end": 13, "people": 2}
    ]
  },
  {
    "rooms": [{"id": "roomSmall", "seats": 4}, {"id": "roomBig", "seats": 10}],
    "requests": [
      {"id": "r_fit", "start": 9, "end": 10, "people": 3}
    ]
  },
  {
    "rooms": [{"id": "roomA", "seats": 6}],
    "requests": [
      {"id": "r_a", "start": 9, "end": 11, "people": 2},
      {"id": "r_conflict", "start": 10, "end": 12, "people": 2}
    ]
  }
]
>>>

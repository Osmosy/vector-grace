<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 1800, "completion_tokens": 1437, "total_tokens": 3237, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 232}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0009885, "allowance": 0.0009885, "tokens": {"input": 1800, "output": 1437, "reasoning": 232, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from src.log import emit


def solve(data: dict) -> dict:
    rooms = data.get("rooms", [])
    bookings_out = []
    busy = {r["id"]: [] for r in rooms}

    for req in data.get("requests", []):
        rid = req["id"]
        start, end, people = req["start"], req["end"], req["people"]

        if end <= start:
            emit("M-APP", "APP.REQUEST_REJECTED", rid, level="INFO",
                 req=["REQ-0001"], detail={"reason": "bad_time", "valid": False,
                                           "start": start, "end": end})
            bookings_out.append({"id": rid, "room": None, "reason": "bad_time"})
            continue

        candidates = [r for r in rooms if r["seats"] >= people]
        if not candidates:
            emit("M-APP", "APP.REQUEST_REJECTED", rid, level="INFO",
                 req=["REQ-0002"], detail={"reason": "too_big", "valid": False,
                                           "people": people})
            bookings_out.append({"id": rid, "room": None, "reason": "too_big"})
            continue

        infos = []
        for idx, room in enumerate(candidates):
            overlap = any(not (end <= s or start >= e)
                          for (s, e) in busy[room["id"]])
            emit("M-APP", "APP.OVERLAP_CHECK", rid, level="INFO",
                 req=["REQ-0003"], detail={"room": room["id"],
                                           "overlap": overlap,
                                           "start": start, "end": end})
            infos.append({"room": room, "idx": idx,
                          "fits": True, "free": not overlap})

        free = [c for c in infos if c["free"]]
        best = min(free, key=lambda c: (c["room"]["seats"], c["idx"])) if free else None

        had_busy_only = not free
        for c in infos:
            better = any((o["room"]["seats"] < c["room"]["seats"] or
                          (o["room"]["seats"] == c["room"]["seats"] and o["idx"] < c["idx"]))
                         for o in free)
            emit("M-APP", "APP.ROOM_CANDIDATE", rid, level="INFO",
                 req=["REQ-0004", "REQ-0005"],
                 detail={"room": c["room"]["id"], "seats": c["room"]["seats"],
                         "fits": c["fits"], "free": c["free"],
                         "picked": c is best,
                         "better_exists": better})

        if best is None:
            emit("M-APP", "APP.REQUEST_REJECTED", rid, level="INFO",
                 req=["REQ-0005"], detail={"reason": "no_room", "valid": False,
                                           "had_busy_only": True})
            bookings_out.append({"id": rid, "room": None, "reason": "no_room"})
            continue

        emit("M-APP", "APP.BOOKED", rid, level="INFO",
             req=["REQ-0003", "REQ-0004", "REQ-0005"],
             detail={"room": best["room"]["id"], "valid": True,
                     "had_busy_only": False, "start": start, "end": end})
        busy[best["room"]["id"]].append((start, end))
        bookings_out.append({"id": rid, "room": best["room"]["id"], "reason": None})

    return {"bookings": bookings_out}
>>>

<<<FILE scenario.json
[
  {
    "rooms": [{"id": "small", "seats": 4}, {"id": "big", "seats": 10}],
    "requests": [
      {"id": "r1", "start": 9, "end": 11, "people": 3},
      {"id": "r2", "start": 11, "end": 13, "people": 2},
      {"id": "r3", "start": 10, "end": 12, "people": 2}
    ]
  },
  {
    "rooms": [{"id": "a", "seats": 4}, {"id": "b", "seats": 4}],
    "requests": [
      {"id": "r4", "start": 9, "end": 10, "people": 3}
    ]
  },
  {
    "rooms": [{"id": "a", "seats": 4}],
    "requests": [
      {"id": "r5", "start": 12, "end": 10, "people": 2},
      {"id": "r6", "start": 10, "end": 10, "people": 2}
    ]
  },
  {
    "rooms": [{"id": "a", "seats": 4}, {"id": "b", "seats": 8}],
    "requests": [
      {"id": "r7", "start": 9, "end": 11, "people": 20}
    ]
  },
  {
    "rooms": [{"id": "a", "seats": 4}],
    "requests": [
      {"id": "r8", "start": 9, "end": 11, "people": 3},
      {"id": "r9", "start": 10, "end": 12, "people": 3}
    ]
  }
]
>>>

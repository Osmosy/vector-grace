<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 2289, "completion_tokens": 1308, "total_tokens": 3597, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 174}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00099735, "allowance": 0.00099735, "tokens": {"input": 2289, "output": 1308, "reasoning": 174, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
def solve(data):
    from src.log import emit

    rooms = data.get("rooms", [])
    bookings = []

    for req in data.get("requests", []):
        rid = req.get("id")
        start = req.get("start")
        end = req.get("end")
        people = req.get("people")

        if end is None or start is None or end <= start:
            emit("M-APP", "APP.REJECT", "c-1", level="INFO",
                 req=["REQ-0001"], detail={"id": rid, "reason": "bad_time",
                                           "start": start, "end": end})
            bookings.append({"id": rid, "room": None, "reason": "bad_time"})
            continue

        fitting = [r for r in rooms if r["seats"] >= people]
        if not fitting:
            max_cap = max((r["seats"] for r in rooms), default=0)
            emit("M-APP", "APP.REJECT", "c-3", level="INFO",
                 req=["REQ-0002"], detail={"id": rid, "reason": "too_big",
                                           "people": people,
                                           "max_capacity": max_cap})
            bookings.append({"id": rid, "room": None, "reason": "too_big"})
            continue

        free = []
        for idx, r in enumerate(fitting):
            overlaps = any(b["room"] == r["id"] and
                           b["start"] < end and start < b["end"]
                           for b in bookings if b.get("room"))
            if not overlaps:
                free.append((r, idx))

        min_free_seats = min((r["seats"] for r, _ in free), default=None)
        emit("M-APP", "APP.CANDIDATES", "c-7", level="INFO",
             req=["REQ-0004"], detail={"id": rid,
                                       "free_count": len(free),
                                       "min_free_seats": min_free_seats})

        if not free:
            emit("M-APP", "APP.REJECT", "c-9", level="INFO",
                 req=["REQ-0005"], detail={"id": rid, "reason": "no_room",
                                           "people": people,
                                           "fitting_rooms": len(fitting)})
            bookings.append({"id": rid, "room": None, "reason": "no_room"})
            continue

        chosen, chosen_idx = None, None
        for r, idx in free:
            if chosen is None or r["seats"] < chosen["seats"]:
                chosen, chosen_idx = r, idx

        if min_free_seats is not None and chosen["seats"] > min_free_seats:
            emit("M-APP", "APP.TIE_BROKEN_LATER", "c-8", level="WARN",
                 req=["REQ-0004"], detail={"id": rid})
        is_min = min_free_seats is not None and chosen["seats"] == min_free_seats

        touching = any(b["room"] == chosen["id"] and b["end"] == start
                       for b in bookings if b.get("room"))
        overlap = any(b["room"] == chosen["id"] and
                      b["start"] < end and start < b["end"]
                      for b in bookings if b.get("room"))
        if overlap:
            emit("M-APP", "APP.OVERLAP", "c-5", level="ERROR",
                 req=["REQ-0003"], detail={"id": rid, "room": chosen["id"]})

        emit("M-APP", "APP.BOOK", "c-6", level="INFO",
             req=["REQ-0003", "REQ-0004"], detail={"id": rid,
                                                   "room": chosen["id"],
                                                   "seats": chosen["seats"],
                                                   "room_index": chosen_idx,
                                                   "is_min_seats": is_min,
                                                   "touching": touching})
        bookings.append({"id": rid, "room": chosen["id"], "reason": None})

    return {"bookings": bookings}
>>>

<<<FILE scenario.json
[
  {
    "rooms": [{"id": "small", "seats": 4}],
    "requests": [
      {"id": "bad_time_case", "start": 11, "end": 10, "people": 2},
      {"id": "too_big_case", "start": 9, "end": 11, "people": 10},
      {"id": "r1", "start": 9, "end": 11, "people": 3}
    ]
  },
  {
    "rooms": [{"id": "a", "seats": 4}, {"id": "b", "seats": 4}, {"id": "big", "seats": 8}],
    "requests": [
      {"id": "tie_case", "start": 9, "end": 11, "people": 2},
      {"id": "touch_first", "start": 11, "end": 13, "people": 2},
      {"id": "no_room_case", "start": 10, "end": 12, "people": 2}
    ]
  }
]
>>>

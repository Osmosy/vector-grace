<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 2379, "completion_tokens": 1165, "total_tokens": 3544, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 137}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00093935, "allowance": 0.00093935, "tokens": {"input": 2379, "output": 1165, "reasoning": 137, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
```src/app.py
def solve(data: dict) -> dict:
    from src.log import emit

    rooms = data.get("rooms", [])
    bookings = []
    busy = {room["id"]: [] for room in rooms}

    for request in data.get("requests", []):
        rid = request["id"]
        start, end = request["start"], request["end"]
        people = request["people"]

        if end <= start:
            emit("M-APP", "APP.REQUEST.REJECTED", rid, level="INFO",
                 req=["REQ-0001"], detail={"request_id": rid, "reason": "bad_time"})
            bookings.append({"id": rid, "room": None, "reason": "bad_time"})
            continue

        fitting = [r for r in rooms if r["seats"] >= people]
        if not fitting:
            emit("M-APP", "APP.REQUEST.REJECTED", rid, level="INFO",
                 req=["REQ-0002"], detail={"request_id": rid, "reason": "too_big"})
            bookings.append({"id": rid, "room": None, "reason": "too_big"})
            continue

        fitting.sort(key=lambda r: (r["seats"], rooms.index(r)))

        chosen = None
        for idx, room in enumerate(fitting):
            intervals = busy[room["id"]]
            if all(end <= s or start >= e for s, e in intervals):
                chosen = (room, idx)
                break

        if chosen is None:
            emit("M-APP", "APP.REQUEST.REJECTED", rid, level="INFO",
                 req=["REQ-0005"], detail={"request_id": rid, "reason": "no_room"})
            bookings.append({"id": rid, "room": None, "reason": "no_room"})
            continue

        room, idx = chosen
        busy[room["id"]].append((start, end))
        emit("M-APP", "APP.ROOM.SELECTED", rid, level="INFO",
             req=["REQ-0004"], detail={"request_id": rid, "room": room["id"],
                                       "seats": room["seats"], "room_index": idx})
        emit("M-APP", "APP.ROOM.BOOKED", rid, level="INFO",
             req=["REQ-0003"], detail={"request_id": rid, "room": room["id"],
                                       "start": start, "end": end})
        emit("M-APP", "APP.REQUEST.BOOKED", rid, level="INFO",
             req=["REQ-0003"], detail={"request_id": rid, "room": room["id"]})
        bookings.append({"id": rid, "room": room["id"], "reason": None})

    return {"bookings": bookings}
```


```scenario.json
[
  {
    "rooms": [{"id": "small", "seats": 4}],
    "requests": [{"id": "bt1", "start": 11, "end": 9, "people": 2},
                 {"id": "bt1b", "start": 10, "end": 10, "people": 2}]
  },
  {
    "rooms": [{"id": "small", "seats": 4}],
    "requests": [{"id": "tb1", "start": 9, "end": 11, "people": 5}]
  },
  {
    "rooms": [{"id": "hall", "seats": 10}],
    "requests": [{"id": "a1", "start": 9, "end": 11, "people": 2},
                 {"id": "a2", "start": 11, "end": 13, "people": 2},
                 {"id": "ov1", "start": 10, "end": 12, "people": 2}]
  },
  {
    "rooms": [{"id": "small", "seats": 4}, {"id": "big", "seats": 8}],
    "requests": [{"id": "fit1", "start": 9, "end": 11, "people": 3}]
  },
  {
    "rooms": [{"id": "first", "seats": 6}, {"id": "second", "seats": 6}],
    "requests": [{"id": "tie1", "start": 9, "end": 11, "people": 2}]
  },
  {
    "rooms": [{"id": "only", "seats": 4}],
    "requests": [{"id": "nr0", "start": 9, "end": 12, "people": 2},
                 {"id": "nr1", "start": 10, "end": 11, "people": 2}]
  }
]
```

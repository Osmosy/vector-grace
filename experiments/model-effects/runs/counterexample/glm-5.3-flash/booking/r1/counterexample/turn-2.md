<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 3511, "completion_tokens": 2725, "total_tokens": 6236, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 1684}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00188915, "allowance": 0.00188915, "tokens": {"input": 3511, "output": 2725, "reasoning": 1684, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
```python
<<<FILE src/app.py
from src.log import emit


def solve(data: dict) -> dict:
    rooms = data.get("rooms", [])
    order = {r["id"]: i for i, r in enumerate(rooms)}
    busy = {r["id"]: [] for r in rooms}
    result = []

    for req in data.get("requests", []):
        rid, s, e, p = req["id"], req["start"], req["end"], req["people"]
        emit("M-APP", "APP.REQUEST", "c-1", level="INFO", req=["REQ-0001"],
             detail={"id": rid, "start": s, "end": e, "people": p})

        # REQ-0001: bad_time
        if e <= s:
            emit("M-APP", "APP.REJECT", "c-1", level="INFO", req=["REQ-0001"],
                 detail={"id": rid, "reason": "bad_time"})
            result.append({"id": rid, "room": None, "reason": "bad_time"})
            continue

        fitting = [r for r in rooms if r["seats"] >= p]
        emit("M-APP", "APP.CAPACITY", "c-1", level="INFO", req=["REQ-0002", "REQ-0005"],
             detail={"id": rid, "fit": len(fitting)})

        # REQ-0002: too_big
        if not fitting:
            emit("M-APP", "APP.REJECT", "c-1", level="INFO", req=["REQ-0002"],
                 detail={"id": rid, "reason": "too_big"})
            result.append({"id": rid, "room": None, "reason": "too_big"})
            continue

        free = [r for r in fitting
                if all(e <= bs or s >= be for bs, be in busy[r["id"]])]

        # REQ-0005: no_room
        if not free:
            emit("M-APP", "APP.REJECT", "c-1", level="INFO", req=["REQ-0005"],
                 detail={"id": rid, "reason": "no_room"})
            result.append({"id": rid, "room": None, "reason": "no_room"})
            continue

        # REQ-0004: минимальное число мест, при равенстве — раньше в списке
        free.sort(key=lambda r: (r["seats"], order[r["id"]]))
        pick = free[0]
        better = any((r["seats"], order[r["id"]]) < (pick["seats"], order[pick["id"]])
                     for r in free)
        emit("M-APP", "APP.PICK", "c-1", level="INFO", req=["REQ-0004"],
             detail={"id": rid, "room": pick["id"], "seats": pick["seats"],
                     "better_exists": better})

        # REQ-0003: пересечений нет (стык разрешён), поэтому OVERLAP не возникает
        busy[pick["id"]].append((s, e))
        emit("M-APP", "APP.BOOK", "c-1", level="INFO", req=["REQ-0003"],
             detail={"id": rid, "room": pick["id"], "start": s, "end": e})
        result.append({"id": rid, "room": pick["id"], "reason": None})

    return {"bookings": result}
>>>
```

```json
<<<FILE scenario.json
[
  {
    "rooms": [
      {"id": "small", "seats": 4},
      {"id": "mid", "seats": 6}
    ],
    "requests": [
      {"id": "r1", "start": 9, "end": 11, "people": 3},
      {"id": "r2", "start": 11, "end": 12, "people": 3},
      {"id": "r3", "start": 9, "end": 12, "people": 2},
      {"id": "r4", "start": 9, "end": 10, "people": 5}
    ]
  },
  {
    "rooms": [
      {"id": "small", "seats": 4}
    ],
    "requests": [
      {"id": "r5", "start": 12, "end": 9, "people": 2}
    ]
  },
  {
    "rooms": [
      {"id": "small", "seats": 4}
    ],
    "requests": [
      {"id": "r6", "start": 9, "end": 11, "people": 10}
    ]
  }
]
>>>
```

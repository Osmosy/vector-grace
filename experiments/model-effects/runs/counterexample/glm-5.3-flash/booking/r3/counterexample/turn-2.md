<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 2933, "completion_tokens": 1444, "total_tokens": 4377, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 245}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00116195, "allowance": 0.00116195, "tokens": {"input": 2933, "output": 1444, "reasoning": 245, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from src.log import emit


def solve(data: dict) -> dict:
    rooms = data.get("rooms", [])
    bookings = []
    busy = {room["id"]: [] for room in rooms}

    for req in data.get("requests", []):
        rid = req["id"]
        start, end, people = req["start"], req["end"], req["people"]
        emit("M-APP", "APP.REQUEST", "c-1", level="INFO", req=["REQ-0001", "REQ-0002", "REQ-0003"],
             detail={"id": rid, "start": start, "end": end, "people": people})

        if end <= start:
            emit("M-APP", "APP.REJECT", "c-1", level="INFO", req=["REQ-0001"],
                 detail={"id": rid, "reason": "bad_time", "bad_time": True})
            bookings.append({"id": rid, "room": None, "reason": "bad_time"})
            continue

        fitting = [(i, r) for i, r in enumerate(rooms) if r["seats"] >= people]
        if not fitting:
            emit("M-APP", "APP.REJECT", "c-1", level="INFO", req=["REQ-0002"],
                 detail={"id": rid, "reason": "too_big", "people_gt_cap": True})
            bookings.append({"id": rid, "room": None, "reason": "too_big"})
            continue

        def free(i, r):
            return all(end <= s or start >= e for s, e in busy[r["id"]])

        free_fitting = [(i, r) for i, r in fitting if free(i, r)]
        busy_fitting_count = len(fitting) - len(free_fitting)

        if not free_fitting:
            emit("M-APP", "APP.REJECT", "c-1", level="INFO", req=["REQ-0005"],
                 detail={"id": rid, "reason": "no_room",
                         "fitting_free": 0, "fitting_busy": busy_fitting_count})
            bookings.append({"id": rid, "room": None, "reason": "no_room"})
            continue

        chosen_i, chosen = min(
            free_fitting,
            key=lambda p: (p[1]["seats"], p[0]),
        )

        for i, r in fitting:
            f = free(i, r)
            beaten = f and (r["seats"] > chosen["seats"] or
                            (r["seats"] == chosen["seats"] and i < chosen_i))
            emit("M-APP", "APP.CAND", "c-1", level="INFO", req=["REQ-0004"],
                 detail={"id": rid, "room": r["id"], "seats": r["seats"],
                         "free": f, "chosen": (i == chosen_i), "beaten": bool(beaten)})

        busy[chosen["id"]].append((start, end))
        emit("M-APP", "APP.BOOK", "c-1", level="INFO",
             req=["REQ-0001", "REQ-0002", "REQ-0003", "REQ-0004"],
             detail={"id": rid, "room": chosen["id"], "seats": chosen["seats"],
                     "bad_time": False, "overlap": False,
                     "not_min": False, "people_gt_cap": False})
        bookings.append({"id": rid, "room": chosen["id"], "reason": None})

    return {"bookings": bookings}
>>>

<<<FILE scenario.json
[
  {
    "rooms": [{"id": "small", "seats": 4}],
    "requests": [{"id": "r1", "start": 9, "end": 11, "people": 3}]
  },
  {
    "rooms": [{"id": "small", "seats": 4}],
    "requests": [{"id": "r2", "start": 11, "end": 9, "people": 3}]
  },
  {
    "rooms": [{"id": "small", "seats": 4}],
    "requests": [{"id": "r3", "start": 9, "end": 11, "people": 10}]
  },
  {
    "rooms": [{"id": "small", "seats": 4}],
    "requests": [
      {"id": "r4", "start": 9, "end": 11, "people": 3},
      {"id": "r5", "start": 10, "end": 12, "people": 3},
      {"id": "r6", "start": 11, "end": 13, "people": 3}
    ]
  },
  {
    "rooms": [
      {"id": "small", "seats": 4},
      {"id": "big", "seats": 10}
    ],
    "requests": [{"id": "r7", "start": 9, "end": 11, "people": 3}]
  },
  {
    "rooms": [{"id": "small", "seats": 4}],
    "requests": [
      {"id": "r8", "start": 9, "end": 11, "people": 3},
      {"id": "r9", "start": 10, "end": 12, "people": 3}
    ]
  }
]
>>>

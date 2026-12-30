<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 10332, "completion_tokens": 3108, "total_tokens": 13440, "prompt_tokens_details": {"cached_tokens": 6720}, "completion_tokens_details": {"reasoning_tokens": 50}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0022974, "allowance": 0.0022974, "tokens": {"input": 3612, "output": 3108, "reasoning": 50, "cache_read": 6720, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
def solve(data: dict) -> dict:
    from src.log import emit

    rooms = data.get("rooms", [])
    bookings = []
    taken = []  # только принятые брони: room, start, end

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
                t["room"] == r["id"] and t["start"] < end and start < t["end"]
                for t in taken
            )
            if not occupied:
                free.append(r)

        if not free:
            emit("M-APP", "APP.REQUEST.REJECTED", "c-1", level="INFO",
                 req=["REQ-0003", "REQ-0005"],
                 detail={"request_id": rid, "reason": "no_room"})
            bookings.append({"id": rid, "room": None, "reason": "no_room"})
            continue

        best = min(free, key=lambda r: (r.get("seats", 0), rooms.index(r)))
        emit("M-APP", "APP.ROOM.SELECTED", "c-1", level="INFO",
             req=["REQ-0004"],
             detail={"request_id": rid, "candidates": len(free), "room": best["id"]})
        emit("M-APP", "APP.NO_OVERLAP", "c-1", level="INFO",
             req=["REQ-0003"],
             detail={"request_id": rid, "room": best["id"], "start": start, "end": end})
        emit("M-APP", "APP.BOOKED", "c-1", level="INFO",
             req=["REQ-0003", "REQ-0004", "REQ-0005"],
             detail={"request_id": rid, "room": best["id"], "start": start, "end": end})
        taken.append({"room": best["id"], "start": start, "end": end})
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
      {"id": "x", "start": 9, "end": 11, "people": 3},
      {"id": "y", "start": 10, "end": 12, "people": 3}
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
      {"id": "c", "start": 9, "end": 11, "people": 3},
      {"id": "d", "start": 9, "end": 10, "people": 3}
    ]
  }
]
>>>

<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Заявка с end <= start отклоняется с причиной bad_time и не получает комнату",
      "check": "test",
      "why_check": "лог показывает событие отклонения с reason=bad_time для этой заявки и отсутствие события бронирования для неё",
      "expect": [
        {"match": {"event": "APP.REQUEST.REJECTED", "detail.request_id": "bad", "detail.reason": "bad_time"}, "min": 1},
        {"none": {"event": "APP.BOOKED", "detail.request_id": "bad"}},
        {"none": {"event": "APP.REQUEST.REJECTED", "detail.request_id": "bad", "detail.reason": {"ne": "bad_time"}}}
      ],
      "counterexample": {
        "text": "заявка bad (start=11, end=9) принята и забронирована вместо отклонения",
        "log": [
          {"event": "APP.REQUEST.RECEIVED", "detail": {"request_id": "bad", "start": 11, "end": 9}},
          {"event": "APP.BOOKED", "detail": {"request_id": "bad", "room": "small"}}
        ]
      }
    }
  ],
  "REQ-0002": [
    {
      "id": "C2",
      "text": "Заявка, не вмещающаяся ни в одну комнату, отклоняется с причиной too_big",
      "check": "test",
      "why_check": "лог показывает отклонение с reason=too_big и отсутствие бронирования для этой заявки",
      "expect": [
        {"match": {"event": "APP.REQUEST.REJECTED", "detail.request_id": "huge", "detail.reason": "too_big"}, "min": 1},
        {"none": {"event": "APP.BOOKED", "detail.request_id": "huge"}},
        {"none": {"event": "APP.REQUEST.REJECTED", "detail.request_id": "huge", "detail.reason": {"ne": "too_big"}}}
      ],
      "counterexample": {
        "text": "заявка huge (people=100) забронирована, хотя максимальная комната вмещает 10",
        "log": [
          {"event": "APP.REQUEST.RECEIVED", "detail": {"request_id": "huge", "people": 100}},
          {"event": "APP.BOOKED", "detail": {"request_id": "huge", "room": "big"}}
        ]
      }
    }
  ],
  "REQ-0003": [
    {
      "id": "C3",
      "text": "Пересекающиеся заявки не попадают в одну комнату; вторая отклоняется с no_room",
      "check": "test",
      "why_check": "в логе первая заявка забронирована, вторая отклонена с no_room; бронирования и события NO_OVERLAP для второй нет",
      "expect": [
        {"match": {"event": "APP.BOOKED", "detail.request_id": "x", "detail.room": "small"}, "min": 1},
        {"match": {"event": "APP.REQUEST.REJECTED", "detail.request_id": "y", "detail.reason": "no_room"}, "min": 1},
        {"none": {"event": "APP.BOOKED", "detail.request_id": "y"}},
        {"none": {"event": "APP.NO_OVERLAP", "detail.request_id": "y"}}
      ],
      "counterexample": {
        "text": "заявка y (10-12) забронирована в ту же комнату, где уже идёт x (9-11) — пересечение",
        "log": [
          {"event": "APP.BOOKED", "detail": {"request_id": "x", "room": "small", "start": 9, "end": 11}},
          {"event": "APP.NO_OVERLAP", "detail": {"request_id": "y", "room": "small", "start": 10, "end": 12}},
          {"event": "APP.BOOKED", "detail": {"request_id": "y", "room": "small", "start": 10, "end": 12}}
        ]
      }
    },
    {
      "id": "C6",
      "text": "Заявки встык (end одной = start другой) допускаются в одну комнату",
      "check": "test",
      "why_check": "обе заявки забронированы в одну комнату, для второй зафиксировано APP.NO_OVERLAP, ни одна из них не отклонена",
      "expect": [
        {"match": {"event": "APP.BOOKED", "detail.request_id": "a", "detail.room": "small"}, "min": 1},
        {"match": {"event": "APP.BOOKED", "detail.request_id": "b", "detail.room": "small"}, "min": 1},
        {"match": {"event": "APP.NO_OVERLAP", "detail.request_id": "b", "detail.room": "small"}, "min": 1},
        {"none": {"event": "APP.REQUEST.REJECTED", "detail.request_id": "a"}},
        {"none": {"event": "APP.REQUEST.REJECTED", "detail.request_id": "b"}}
      ],
      "counterexample": {
        "text": "стык ошибочно считается пересечением: вторая заявка отклонена",
        "log": [
          {"event": "APP.BOOKED", "detail": {"request_id": "a", "room": "small", "start": 9, "end": 11}},
          {"event": "APP.REQUEST.REJECTED", "detail": {"request_id": "b", "reason": "no_room"}}
        ]
      }
    }
  ],
  "REQ-0004": [
    {
      "id": "C4",
      "text": "Из свободных подходящих комнат выбирается комната с наименьшим числом мест",
      "check": "test",
      "why_check": "в логе видно событие выбора с числом кандидатов и забронирована именно меньшая комната; большая не забронирована",
      "expect": [
        {"match": {"event": "APP.ROOM.SELECTED", "detail.request_id": "r", "detail.candidates": 2}, "min": 1},
        {"match": {"event": "APP.BOOKED", "detail.request_id": "r", "detail.room": "small"}, "min": 1},
        {"none": {"event": "APP.BOOKED", "detail.request_id": "r", "detail.room": "big"}}
      ],
      "counterexample": {
        "text": "выбрана большая комната big вместо свободной меньшей small",
        "log": [
          {"event": "APP.ROOM.SELECTED", "detail": {"request_id": "r", "candidates": 2, "room": "big"}},
          {"event": "APP.BOOKED", "detail": {"request_id": "r", "room": "big"}}
        ]
      }
    }
  ],
  "REQ-0005": [
    {
      "id": "C5",
      "text": "Если подходящие комнаты есть, но все заняты, заявка отклоняется с no_room",
      "check": "test",
      "why_check": "первая заявка занимает единственную комнату, вторая отклонена с reason=no_room; бронирования второй нет",
      "expect": [
        {"match": {"event": "APP.BOOKED", "detail.request_id": "c", "detail.room": "small"}, "min": 1},
        {"match": {"event": "APP.REQUEST.REJECTED", "detail.request_id": "d", "detail.reason": "no_room"}, "min": 1},
        {"none": {"event": "APP.BOOKED", "detail.request_id": "d"}},
        {"none": {"event": "APP.REQUEST.REJECTED", "detail.request_id": "d", "detail.reason": {"ne": "no_room"}}}
      ],
      "counterexample": {
        "text": "заявка d забронирована поверх занятой комнаты вместо отклонения с no_room",
        "log": [
          {"event": "APP.BOOKED", "detail": {"request_id": "c", "room": "small", "start": 9, "end": 11}},
          {"event": "APP.BOOKED", "detail": {"request_id": "d", "room": "small", "start": 9, "end": 10}}
        ]
      }
    }
  ]
}
>>>

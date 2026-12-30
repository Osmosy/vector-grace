<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 4640, "completion_tokens": 4215, "total_tokens": 8855, "prompt_tokens_details": {"cached_tokens": 2240}, "completion_tokens_details": {"reasoning_tokens": 950}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0025347, "allowance": 0.0025347, "tokens": {"input": 2400, "output": 4215, "reasoning": 950, "cache_read": 2240, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Заявка с end <= start отклоняется с причиной bad_time и не получает комнаты",
      "check": "test",
      "why_check": "в логе для заявки bt1 видна запись отклонения с причиной bad_time; отклонений этой заявки с другими причинами нет",
      "expect": [
        {"match": {"event": "APP.REJECT", "detail.id": "bt1", "detail.reason": "bad_time"}, "min": 1},
        {"none": {"event": "APP.REJECT", "detail.id": "bt1", "detail.reason": {"in": ["too_big", "no_room"]}}}
      ],
      "counterexample": {
        "text": "заявка с end <= start отклонена с неверной причиной too_big вместо bad_time",
        "log": [
          {"event": "APP.REQUEST", "detail": {"id": "bt1", "start": 11, "end": 9, "people": 3}},
          {"event": "APP.REJECT", "detail": {"id": "bt1", "reason": "too_big"}}
        ]
      }
    }
  ],
  "REQ-0002": [
    {
      "id": "C2",
      "text": "Заявка, не вмещающаяся ни в одну комнату по числу людей, отклоняется с причиной too_big",
      "check": "test",
      "why_check": "в логе для заявки tb1 видны проверка вместимости (APP.CAPACITY с fits=false) и отклонение именно с причиной too_big; других отклонений этой заявки нет",
      "expect": [
        {"match": {"event": "APP.CAPACITY", "detail.id": "tb1", "detail.fits": false}, "min": 1},
        {"match": {"event": "APP.REJECT", "detail.id": "tb1", "detail.reason": "too_big"}, "min": 1},
        {"none": {"event": "APP.REJECT", "detail.id": "tb1", "detail.reason": {"in": ["bad_time", "no_room"]}}}
      ],
      "counterexample": {
        "text": "заявка больше любой комнаты отклонена как no_room вместо too_big",
        "log": [
          {"event": "APP.REQUEST", "detail": {"id": "tb1", "start": 9, "end": 11, "people": 10}},
          {"event": "APP.CAPACITY", "detail": {"id": "tb1", "people": 10, "max_seats": 4, "fits": false}},
          {"event": "APP.REJECT", "detail": {"id": "tb1", "reason": "no_room"}}
        ]
      }
    }
  ],
  "REQ-0003": [
    {
      "id": "C3",
      "text": "Пересекающиеся заявки не попадают в одну комнату; встык (end == start) разрешён",
      "check": "test",
      "why_check": "обе стыковые заявки adj1 и adj2 размещены в одной комнате, при этом для них нет ни одной записи APP.OVERLAP о пересечении",
      "expect": [
        {"match": {"event": "APP.BOOK", "detail.id": "adj1"}, "min": 1},
        {"match": {"event": "APP.BOOK", "detail.id": "adj2"}, "min": 1},
        {"none": {"event": "APP.OVERLAP", "detail.id": {"in": ["adj1", "adj2"]}}}
      ],
      "counterexample": {
        "text": "вторая заявка поставлена в комнату поверх уже занятого интервала — в логе фиксируется пересечение",
        "log": [
          {"event": "APP.REQUEST", "detail": {"id": "adj1", "start": 9, "end": 11, "people": 3}},
          {"event": "APP.BOOK", "detail": {"id": "adj1", "room": "small", "seats": 4}},
          {"event": "APP.REQUEST", "detail": {"id": "adj2", "start": 10, "end": 12, "people": 3}},
          {"event": "APP.OVERLAP", "detail": {"id": "adj2", "room": "small", "busy_start": 9, "busy_end": 11}},
          {"event": "APP.BOOK", "detail": {"id": "adj2", "room": "small", "seats": 4}}
        ]
      }
    }
  ],
  "REQ-0004": [
    {
      "id": "C4",
      "text": "Из свободных подходящих комнат выбирается наименьшая по числу мест; при равенстве — первая в списке",
      "check": "test",
      "why_check": "для заявки min1 решатель логирует выбор с флагом minimal=true (минимум среди свободных подходящих, при равенстве — с меньшим индексом) и не логирует пропусков меньших свободных комнат",
      "expect": [
        {"match": {"event": "APP.SELECT", "detail.id": "min1", "detail.minimal": true}, "min": 1},
        {"none": {"event": "APP.SELECT", "detail.id": "min1", "detail.minimal": false}},
        {"none": {"event": "APP.SKIP", "detail.id": "min1", "detail.why": "larger_free_available"}}
      ],
      "counterexample": {
        "text": "выбрана большая комната, хотя свободна и подходит меньшая — флаг minimal ложен и зафиксирован пропуск меньшей",
        "log": [
          {"event": "APP.REQUEST", "detail": {"id": "min1", "start": 9, "end": 11, "people": 3}},
          {"event": "APP.SKIP", "detail": {"id": "min1", "room": "small", "seats": 4, "why": "larger_free_available"}},
          {"event": "APP.SELECT", "detail": {"id": "min1", "room": "large", "seats": 10, "minimal": false}}
        ]
      }
    }
  ],
  "REQ-0005": [
    {
      "id": "C5",
      "text": "Если подходящие комнаты есть, но все заняты, заявка отклоняется с причиной no_room",
      "check": "test",
      "why_check": "для заявки ov2 в логе виден список подходящих комнат (suitable >= 1) при отсутствии свободных и отклонение именно с причиной no_room; других отклонений этой заявки нет",
      "expect": [
        {"match": {"event": "APP.CANDIDATES", "detail.id": "ov2", "detail.suitable": {"gte": 1}, "detail.free": 0}, "min": 1},
        {"match": {"event": "APP.REJECT", "detail.id": "ov2", "detail.reason": "no_room"}, "min": 1},
        {"none": {"event": "APP.REJECT", "detail.id": "ov2", "detail.reason": {"in": ["bad_time", "too_big"]}}}
      ],
      "counterexample": {
        "text": "при занятых подходящих комнатах отклонение выдано как too_big вместо no_room",
        "log": [
          {"event": "APP.REQUEST", "detail": {"id": "ov2", "start": 9, "end": 11, "people": 3}},
          {"event": "APP.CANDIDATES", "detail": {"id": "ov2", "suitable": 1, "free": 0}},
          {"event": "APP.REJECT", "detail": {"id": "ov2", "reason": "too_big"}}
        ]
      }
    }
  ]
}
>>>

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
    "requests": [{"id": "bt1", "start": 11, "end": 9, "people": 3}]
  },
  {
    "rooms": [{"id": "small", "seats": 4}],
    "requests": [{"id": "tb1", "start": 9, "end": 11, "people": 10}]
  },
  {
    "rooms": [{"id": "small", "seats": 4}],
    "requests": [
      {"id": "adj1", "start": 9, "end": 11, "people": 3},
      {"id": "adj2", "start": 11, "end": 13, "people": 3}
    ]
  },
  {
    "rooms": [
      {"id": "small", "seats": 4},
      {"id": "large", "seats": 10}
    ],
    "requests": [{"id": "min1", "start": 9, "end": 11, "people": 3}]
  },
  {
    "rooms": [{"id": "small", "seats": 4}],
    "requests": [
      {"id": "ov1", "start": 9, "end": 11, "people": 3},
      {"id": "ov2", "start": 10, "end": 12, "people": 3}
    ]
  }
]
>>>

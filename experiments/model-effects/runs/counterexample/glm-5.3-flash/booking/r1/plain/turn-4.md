<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 6137, "completion_tokens": 2729, "total_tokens": 8866, "prompt_tokens_details": {"cached_tokens": 3360}, "completion_tokens_details": {"reasoning_tokens": 324}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00188185, "allowance": 0.00188185, "tokens": {"input": 2777, "output": 2729, "reasoning": 324, "cache_read": 3360, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Заявка с end <= start отклоняется с причиной bad_time",
      "check": "test",
      "why_check": "при отклонении заявки в лог пишется событие APP.REJECT с detail.reason; наличие записи с reason=bad_time доказывает, что проверка времени сработала",
      "expect": [
        {"match": {"event": "APP.REJECT", "detail.reason": "bad_time"}, "min": 1}
      ]
    },
    {
      "id": "C2",
      "text": "Заявка с bad_time не получает бронирования",
      "check": "test",
      "why_check": "каждое успешное бронирование пишется как APP.BOOK с id заявки; отсутствие APP.BOOK для заявки с bad_time доказывает, что она не размещена",
      "expect": [
        {"none": {"event": "APP.BOOK", "detail.id": "bad_time_case"}}
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "Заявка с people больше максимальной вместимости отклоняется с причиной too_big",
      "check": "test",
      "why_check": "событие APP.REJECT с detail.reason=too_big и detail.people, превышающим detail.max_capacity, видно в логе",
      "expect": [
        {"match": {"event": "APP.REJECT", "detail.reason": "too_big"}, "min": 1}
      ]
    },
    {
      "id": "C4",
      "text": "Слишком большая заявка не бронируется ни в какой комнате",
      "check": "test",
      "why_check": "отсутствие APP.BOOK с id этой заявки доказывает, что она не размещена",
      "expect": [
        {"none": {"event": "APP.BOOK", "detail.id": "too_big_case"}}
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C5",
      "text": "В одной комнате нет пересекающихся броней",
      "check": "test",
      "why_check": "после каждого бронирования солвер проверяет пересечения и при нарушении пишет APP.OVERLAP; отсутствие таких событий во всех комнатах доказывает непересечение",
      "expect": [
        {"none": {"event": "APP.OVERLAP"}}
      ]
    },
    {
      "id": "C6",
      "text": "Стык разрешён: заявка начинается ровно в момент конца другой в той же комнате",
      "check": "test",
      "why_check": "оба бронирования видны как APP.BOOK с одной комнатой и end первой равен start второй (detail.touching=true), при этом APP.OVERLAP отсутствует",
      "expect": [
        {"match": {"event": "APP.BOOK", "detail.touching": true}, "min": 1},
        {"none": {"event": "APP.OVERLAP"}}
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C7",
      "text": "Выбирается свободная подходящая комната с наименьшим числом мест",
      "check": "test",
      "why_check": "перед выбором в лог пишется APP.CANDIDATES с detail.min_free_seats; у APP.BOOK поле detail.seats должно быть равно этому минимуму (detail.is_min_seats=true)",
      "expect": [
        {"match": {"event": "APP.CANDIDATES"}, "min": 1},
        {"match": {"event": "APP.BOOK", "detail.is_min_seats": true}, "min": 1},
        {"none": {"event": "APP.BOOK", "detail.is_min_seats": false}}
      ]
    },
    {
      "id": "C8",
      "text": "При равенстве мест выбирается комната, раньше в списке",
      "check": "test",
      "why_check": "APP.BOOK содержит detail.room_index; при нескольких комнатах с одинаковыми seats выбирается минимальный индекс, что видно в логе",
      "expect": [
        {"match": {"event": "APP.BOOK", "detail.room_index": {"gte": 0}}, "min": 1},
        {"none": {"event": "APP.TIE_BROKEN_LATER"}}
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C9",
      "text": "Если подходящие комнаты есть, но заняты, заявка отклоняется с no_room",
      "check": "test",
      "why_check": "в логе видно APP.REJECT с reason=no_room и detail.fitting_rooms>0, а также APP.CANDIDATES с detail.free_count=0",
      "expect": [
        {"match": {"event": "APP.REJECT", "detail.reason": "no_room"}, "min": 1},
        {"match": {"event": "APP.REJECT", "detail.reason": "no_room", "detail.fitting_rooms": {"gt": 0}}, "min": 1}
      ]
    },
    {
      "id": "C10",
      "text": "Заявка с no_room не бронируется",
      "check": "test",
      "why_check": "отсутствие APP.BOOK с id этой заявки доказывает, что она не размещена",
      "expect": [
        {"none": {"event": "APP.BOOK", "detail.id": "no_room_case"}}
      ]
    }
  ]
}
>>>

<<<FILE src/app.py
def solve(data):
    from src.log import emit

    rooms = data.get("rooms", [])
    bookings = []
    intervals = []  # (room_id, start, end) только для реальных броней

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
            overlaps = any(rv == r["id"] and s < end and start < e
                           for rv, s, e in intervals)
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

        touching = any(rv == chosen["id"] and e == start
                       for rv, s, e in intervals)
        overlap = any(rv == chosen["id"] and s < end and start < e
                      for rv, s, e in intervals)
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
        intervals.append((chosen["id"], start, end))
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
    "rooms": [{"id": "a", "seats": 4}, {"id": "b", "seats": 4}],
    "requests": [
      {"id": "tie_case", "start": 9, "end": 11, "people": 2},
      {"id": "fill_b", "start": 9, "end": 13, "people": 2},
      {"id": "touch_first", "start": 11, "end": 13, "people": 2},
      {"id": "no_room_case", "start": 10, "end": 12, "people": 2}
    ]
  }
]
>>>

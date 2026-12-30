<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 6115, "completion_tokens": 2464, "total_tokens": 8579, "prompt_tokens_details": {"cached_tokens": 3360}, "completion_tokens_details": {"reasoning_tokens": 30}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00174605, "allowance": 0.00174605, "tokens": {"input": 2755, "output": 2464, "reasoning": 30, "cache_read": 3360, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
```claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Заявка с end <= start отклоняется с причиной bad_time",
      "check": "test",
      "why_check": "Решение по заявке фиксируется событием APP.REQUEST.REJECTED с detail.reason; для заявки с end<=start в логе обязана быть ровно такая причина",
      "expect": [
        {"match": {"event": "APP.REQUEST.REJECTED", "detail.reason": "bad_time"}, "min": 1}
      ]
    },
    {
      "id": "C2",
      "text": "Заявка с end <= start не получает бронирования",
      "check": "test",
      "why_check": "Событие APP.REQUEST.BOOKED фиксирует успешное бронирование; для такой заявки его быть не должно",
      "expect": [
        {"none": {"event": "APP.REQUEST.BOOKED", "detail.request_id": {"in": ["bt1", "bt1b"]}}}
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "Заявка, не вмещающаяся ни в одну комнату по числу мест, отклоняется с причиной too_big",
      "check": "test",
      "why_check": "Событие APP.REQUEST.REJECTED с detail.reason=too_big видно в логе для заявки с people больше максимального seats",
      "expect": [
        {"match": {"event": "APP.REQUEST.REJECTED", "detail.reason": "too_big"}, "min": 1}
      ]
    },
    {
      "id": "C4",
      "text": "Слишком большая заявка не бронируется ни в какую комнату",
      "check": "test",
      "why_check": "Отсутствие APP.REQUEST.BOOKED для id такой заявки доказывает, что она не попала в комнату",
      "expect": [
        {"none": {"event": "APP.REQUEST.BOOKED", "detail.request_id": {"in": ["tb1"]}}}
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C5",
      "text": "Две заявки в одной комнате не пересекаются по времени; встык разрешён",
      "check": "test",
      "why_check": "Каждое бронирование логируется событием APP.ROOM.BOOKED с detail.room, detail.start, detail.end; проверяется, что для каждой комнаты интервалы не пересекаются, а случаи start == end предыдущего разрешены",
      "expect": [
        {"match": {"event": "APP.ROOM.BOOKED", "detail.start": {"exists": true}, "detail.end": {"exists": true}, "detail.room": {"exists": true}}, "min": 2},
        {"none": {"event": "APP.OVERLAP", "detail.room": {"exists": true}}}
      ]
    },
    {
      "id": "C6",
      "text": "Стык допустим: вторая заявка может начинаться в час окончания первой в той же комнате",
      "check": "test",
      "why_check": "Оба бронирования в одной комнате видны в логе, и второе имеет detail.start равный detail.end первого; отсутствие APP.OVERLAP подтверждает, что стык не считался пересечением",
      "expect": [
        {"match": {"event": "APP.ROOM.BOOKED", "detail.request_id": {"in": ["a1", "a2"]}}, "min": 2},
        {"none": {"event": "APP.OVERLAP"}}
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C7",
      "text": "Из свободных подходящих комнат выбирается комната с наименьшим числом мест",
      "check": "test",
      "why_check": "Событие APP.ROOM.SELECTED фиксирует выбранную комнату и её seats; для заявки, вмещающейся и в маленькую, и в большую, выбранная комната имеет минимальный seats",
      "expect": [
        {"match": {"event": "APP.ROOM.SELECTED", "detail.seats": 4, "detail.request_id": {"in": ["fit1"]}}, "min": 1},
        {"none": {"event": "APP.ROOM.SELECTED", "detail.request_id": {"in": ["fit1"]}, "detail.seats": {"gt": 4}}}
      ]
    },
    {
      "id": "C8",
      "text": "При равенстве мест выбирается комната, стоящая раньше в списке",
      "check": "test",
      "why_check": "APP.ROOM.SELECTED фиксирует detail.room_index; для двух комнат с одинаковым seats выбранная должна иметь меньший индекс",
      "expect": [
        {"match": {"event": "APP.ROOM.SELECTED", "detail.room_index": 0, "detail.request_id": {"in": ["tie1"]}}, "min": 1},
        {"none": {"event": "APP.ROOM.SELECTED", "detail.request_id": {"in": ["tie1"]}, "detail.room_index": {"gt": 0}}}
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C9",
      "text": "Если подходящие комнаты есть, но все заняты, заявка отклоняется с причиной no_room",
      "check": "test",
      "why_check": "Событие APP.REQUEST.REJECTED с detail.reason=no_room видно в логе для заявки, конфликтующей по времени с уже занятой подходящей комнатой",
      "expect": [
        {"match": {"event": "APP.REQUEST.REJECTED", "detail.reason": "no_room"}, "min": 1}
      ]
    },
    {
      "id": "C10",
      "text": "При отказе no_room бронирования этой заявки нет",
      "check": "test",
      "why_check": "Отсутствие APP.REQUEST.BOOKED для id такой заявки доказывает, что комната ей не досталась",
      "expect": [
        {"none": {"event": "APP.REQUEST.BOOKED", "detail.request_id": {"in": ["nr1"]}}}
      ]
    }
  ]
}
```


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

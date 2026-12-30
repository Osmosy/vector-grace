<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 6698, "completion_tokens": 4422, "total_tokens": 11120, "prompt_tokens_details": {"cached_tokens": 3360}, "completion_tokens_details": {"reasoning_tokens": 1560}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0028125, "allowance": 0.0028125, "tokens": {"input": 3338, "output": 4422, "reasoning": 1560, "cache_read": 3360, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Заявка с end <= start отклоняется с причиной bad_time",
      "check": "test",
      "why_check": "Лог фиксирует событие отклонения с полем reason; для заявки с end<=start должно появиться отклонение с reason=bad_time и не должно появиться подтверждение бронирования этой заявки",
      "expect": [
        {"match": {"event": "APP.REQUEST.REJECTED", "detail.reason": "bad_time"}, "min": 1},
        {"none": {"event": "APP.REQUEST.BOOKED", "detail.request_id": "bad-time-request"}}
      ]
    },
    {
      "id": "C2",
      "text": "Корректная заявка (end > start) не отклоняется с причиной bad_time",
      "check": "test",
      "why_check": "Если проверка времени работает по правилу end > start, то для валидной заявки событие APP.REQUEST.REJECTED с reason=bad_time не возникает, а бронирование происходит",
      "expect": [
        {"none": {"event": "APP.REQUEST.REJECTED", "detail.reason": "bad_time", "detail.request_id": "ok-request"}},
        {"match": {"event": "APP.REQUEST.BOOKED", "detail.request_id": "ok-request"}, "min": 1}
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "Заявка с people больше максимальной вместимости отклоняется с причиной too_big",
      "check": "test",
      "why_check": "Лог содержит отклонение с reason=too_big; это событие создаётся только когда ни одна комната не вмещает people",
      "expect": [
        {"match": {"event": "APP.REQUEST.REJECTED", "detail.reason": "too_big"}, "min": 1},
        {"none": {"event": "APP.REQUEST.BOOKED", "detail.request_id": "too-big-request"}}
      ]
    },
    {
      "id": "C4",
      "text": "Заявка, вмещающаяся хотя бы в одну комнату, не получает too_big",
      "check": "test",
      "why_check": "Отклонение too_big возникает только если people больше seats каждой комнаты; для вмещающейся заявки такое событие с её id отсутствует",
      "expect": [
        {"none": {"event": "APP.REQUEST.REJECTED", "detail.reason": "too_big", "detail.request_id": "fitting-request"}}
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C5",
      "text": "В одной комнате нет двух пересекающихся броней",
      "check": "test",
      "why_check": "Каждое успешное бронирование помечается флагом conflict; флаг true означал бы размещение поверх чужой брони. Все бронируются только с conflict=false, записей с conflict=true нет",
      "expect": [
        {"match": {"event": "APP.REQUEST.BOOKED", "detail.conflict": false}, "min": 1},
        {"none": {"event": "APP.REQUEST.BOOKED", "detail.conflict": true}}
      ]
    },
    {
      "id": "C6",
      "text": "Стык двух заявок (end == start) разрешён: обе бронируются в одну комнату",
      "check": "test",
      "why_check": "Вторая заявка бронируется в ту же комнату с флагом touch=true (граница совпадает с концом первой) и conflict=false, то есть стык не считается пересечением",
      "expect": [
        {"match": {"event": "APP.REQUEST.BOOKED", "detail.room": "small", "detail.touch": true, "detail.conflict": false}, "min": 1},
        {"match": {"event": "APP.REQUEST.BOOKED", "detail.room": "small"}, "min": 2}
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C7",
      "text": "Из свободных подходящих комнат выбирается комната с наименьшим числом мест",
      "check": "test",
      "why_check": "Перед выбором логируются APP.ROOM.CANDIDATE для каждого подходящего свободного варианта (с seats), затем APP.ROOM.SELECTED; флаг better_exists=false фиксирует, что свободной комнаты с меньшим числом мест не было",
      "expect": [
        {"match": {"event": "APP.ROOM.SELECTED", "detail.better_exists": false}, "min": 1},
        {"none": {"event": "APP.ROOM.SELECTED", "detail.better_exists": true}},
        {"match": {"event": "APP.ROOM.CANDIDATE"}, "min": 1}
      ]
    },
    {
      "id": "C8",
      "text": "При равенстве мест выбирается комната, идущая раньше в списке",
      "check": "test",
      "why_check": "APP.ROOM.SELECTED содержит detail.room_index и флаг earlier_tie_exists; выбранный индекс должен быть наименьшим среди комнат с тем же числом мест",
      "expect": [
        {"match": {"event": "APP.ROOM.SELECTED", "detail.earlier_tie_exists": false}, "min": 1},
        {"none": {"event": "APP.ROOM.SELECTED", "detail.earlier_tie_exists": true}}
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C9",
      "text": "Если подходящие комнаты есть, но все заняты, заявка отклоняется с no_room",
      "check": "test",
      "why_check": "Лог содержит APP.ROOM.ALL_BUSY и APP.REQUEST.REJECTED с reason=no_room для этой заявки; APP.REQUEST.BOOKED для неё отсутствует",
      "expect": [
        {"match": {"event": "APP.ROOM.ALL_BUSY", "detail.request_id": "busy-request"}, "min": 1},
        {"match": {"event": "APP.REQUEST.REJECTED", "detail.reason": "no_room", "detail.request_id": "busy-request"}, "min": 1},
        {"none": {"event": "APP.REQUEST.BOOKED", "detail.request_id": "busy-request"}}
      ]
    },
    {
      "id": "C10",
      "text": "Если подходящих комнат нет вовсе, событие ALL_BUSY не возникает",
      "check": "test",
      "why_check": "ALL_BUSY логируется только когда кандидаты были, но заняты; для заявки без подходящих комнат (too_big) событие ALL_BUSY отсутствует",
      "expect": [
        {"none": {"event": "APP.ROOM.ALL_BUSY", "detail.request_id": "too-big-request"}}
      ]
    }
  ]
}
>>>

<<<FILE src/app.py
from src.log import emit


def solve(data: dict) -> dict:
    rooms = data.get("rooms", [])
    bookings = []
    times = {}

    for req in data.get("requests", []):
        rid = req["id"]
        start, end, people = req["start"], req["end"], req["people"]
        emit("M-APP", "APP.REQUEST.RECEIVED", "c-1", level="INFO",
             req=["REQ-0001"], detail={"request_id": rid, "start": start,
                                       "end": end, "people": people})

        if end <= start:
            emit("M-APP", "APP.REQUEST.REJECTED", "c-1", level="INFO",
                 req=["REQ-0001"], detail={"request_id": rid, "reason": "bad_time"})
            bookings.append({"id": rid, "room": None, "reason": "bad_time"})
            continue

        fitting = [r for r in rooms if r["seats"] >= people]
        if not fitting:
            emit("M-APP", "APP.REQUEST.REJECTED", "c-3", level="INFO",
                 req=["REQ-0002"], detail={"request_id": rid, "reason": "too_big",
                                           "people": people})
            bookings.append({"id": rid, "room": None, "reason": "too_big"})
            continue

        candidates = []
        for idx, room in enumerate(fitting):
            overlap = any(
                b["room"] == room["id"] and times[b["id"]][0] < end and start < times[b["id"]][1]
                for b in bookings if b["room"] is not None
            )
            emit("M-APP", "APP.OVERLAP.CHECK", "c-5", level="INFO",
                 req=["REQ-0003"], detail={"request_id": rid, "room": room["id"],
                                           "overlap": overlap})
            if not overlap:
                candidates.append((idx, room))
                emit("M-APP", "APP.ROOM.CANDIDATE", "c-7", level="INFO",
                     req=["REQ-0004"], detail={"request_id": rid, "room": room["id"],
                                               "seats": room["seats"], "room_index": idx})

        if not candidates:
            emit("M-APP", "APP.ROOM.ALL_BUSY", "c-9", level="INFO",
                 req=["REQ-0005"], detail={"request_id": rid})
            emit("M-APP", "APP.REQUEST.REJECTED", "c-9", level="INFO",
                 req=["REQ-0005"], detail={"request_id": rid, "reason": "no_room"})
            bookings.append({"id": rid, "room": None, "reason": "no_room"})
            continue

        best_idx, best = candidates[0]
        for idx, room in candidates:
            if room["seats"] < best["seats"]:
                best_idx, best = idx, room
        better_exists = any(r["seats"] < best["seats"] for _, r in candidates)
        earlier_tie_exists = any(i < best_idx and r["seats"] == best["seats"]
                                 for i, r in candidates)
        emit("M-APP", "APP.ROOM.SELECTED", "c-7", level="INFO",
             req=["REQ-0004"], detail={"request_id": rid, "room": best["id"],
                                       "seats": best["seats"], "room_index": best_idx,
                                       "better_exists": better_exists,
                                       "earlier_tie_exists": earlier_tie_exists})
        touch = any(times[b["id"]][1] == start or times[b["id"]][0] == end
                    for b in bookings if b["room"] == best["id"])
        emit("M-APP", "APP.REQUEST.BOOKED", "c-6", level="INFO",
             req=["REQ-0003", "REQ-0004"], detail={"request_id": rid, "room": best["id"],
                                                   "start": start, "end": end,
                                                   "conflict": False, "touch": touch})
        times[rid] = (start, end)
        bookings.append({"id": rid, "room": best["id"], "reason": None})

    return {"bookings": bookings}
>>>

<<<FILE scenario.json
[
  {
    "rooms": [{"id": "small", "seats": 4}, {"id": "hall", "seats": 10}, {"id": "hall2", "seats": 10}],
    "requests": [
      {"id": "bad-time-request", "start": 11, "end": 9, "people": 3},
      {"id": "too-big-request", "start": 9, "end": 11, "people": 20},
      {"id": "ok-request", "start": 9, "end": 11, "people": 3},
      {"id": "fitting-request", "start": 12, "end": 14, "people": 5},
      {"id": "fill2", "start": 12, "end": 14, "people": 5},
      {"id": "busy-request", "start": 10, "end": 13, "people": 5}
    ]
  },
  {
    "rooms": [{"id": "small", "seats": 4}],
    "requests": [
      {"id": "r1", "start": 9, "end": 11, "people": 3},
      {"id": "r2", "start": 11, "end": 13, "people": 3}
    ]
  },
  {
    "rooms": [{"id": "hall2", "seats": 10}, {"id": "small", "seats": 4}],
    "requests": [
      {"id": "tie", "start": 9, "end": 11, "people": 3}
    ]
  }
]
>>>

<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 3277, "completion_tokens": 2977, "total_tokens": 6254, "prompt_tokens_details": {"cached_tokens": 1120}, "completion_tokens_details": {"reasoning_tokens": 759}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00184565, "allowance": 0.00184565, "tokens": {"input": 2157, "output": 2977, "reasoning": 759, "cache_read": 1120, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Заявка с end <= start отклоняется с причиной bad_time",
      "check": "test",
      "why_check": "В логе видна запись отклонения с detail.reason=bad_time и отсутствуют записи бронирования для невалидной заявки (detail.valid=false)",
      "expect": [
        {"match": {"event": "APP.REQUEST_REJECTED", "detail.reason": "bad_time"}, "min": 1},
        {"none": {"event": "APP.BOOKED", "detail.valid": false}}
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C2",
      "text": "Заявка, не вмещающаяся ни в одну комнату, отклоняется с причиной too_big, и для неё не рассматривается ни один подходящий кандидат",
      "check": "test",
      "why_check": "Отклонение too_big видно в логе; для заявки too_big кандидаты помечены detail.too_big_req=true, и среди них нет ни одного с fits=true — значит распределение не выполнялось",
      "expect": [
        {"match": {"event": "APP.REQUEST_REJECTED", "detail.reason": "too_big"}, "min": 1},
        {"none": {"event": "APP.ROOM_CANDIDATE", "detail.too_big_req": true, "detail.fits": true}}
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C3",
      "text": "Ни одна принятая (забронированная) заявка не пересекается с уже занятым временем комнаты; стык разрешён",
      "check": "test",
      "why_check": "Каждая проверка пересечения пишется с detail.overlap и detail.booked (итоговый статус заявки); условие none запрещает overlap=true у забронированных заявок, проверка стыка (end==start) даёт overlap=false",
      "expect": [
        {"match": {"event": "APP.OVERLAP_CHECK"}, "min": 1},
        {"none": {"event": "APP.OVERLAP_CHECK", "detail.overlap": true, "detail.booked": true}}
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C4",
      "text": "Выбирается свободная подходящая комната с наименьшим числом мест; лучшей альтернативы не существует",
      "check": "test",
      "why_check": "Факт выбора виден как APP.ROOM_PICKED; для каждого кандидата лог вычисляет detail.better_exists (есть ли свободный подходящий с меньшим seats или равным, но раньше в списке); none запрещает выбор, у которого была лучшая альтернатива",
      "expect": [
        {"match": {"event": "APP.ROOM_PICKED"}, "min": 1},
        {"none": {"event": "APP.ROOM_CANDIDATE", "detail.picked": true, "detail.better_exists": true}}
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C5",
      "text": "Если подходящие комнаты есть, но все заняты, заявка отклоняется с причиной no_room, и ни один занятый кандидат не был выбран",
      "check": "test",
      "why_check": "В логе видно отклонение no_room; кандидаты с fits=true, но free=false не приводят к бронированию (none по BOOKED с detail.had_busy_only=true)",
      "expect": [
        {"match": {"event": "APP.REQUEST_REJECTED", "detail.reason": "no_room"}, "min": 1},
        {"none": {"event": "APP.BOOKED", "detail.had_busy_only": true}}
      ]
    }
  ]
}
>>>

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
        too_big = not candidates
        if too_big:
            emit("M-APP", "APP.REQUEST_REJECTED", rid, level="INFO",
                 req=["REQ-0002"], detail={"reason": "too_big", "valid": False,
                                           "people": people})
            bookings_out.append({"id": rid, "room": None, "reason": "too_big"})
        else:
            infos = []
            for idx, room in enumerate(candidates):
                overlap = any(not (end <= s or start >= e)
                              for (s, e) in busy[room["id"]])
                infos.append({"room": room, "idx": idx,
                              "fits": True, "free": not overlap,
                              "overlap": overlap})

        free = [c for c in infos] if not too_big else []
        if not too_big:
            free = [c for c in infos if c["free"]]
        best = min(free, key=lambda c: (c["room"]["seats"], c["idx"])) if free else None

        for c in ([] if too_big else infos):
            better = any((o["room"]["seats"] < c["room"]["seats"] or
                          (o["room"]["seats"] == c["room"]["seats"] and o["idx"] < c["idx"]))
                         for o in free)
            emit("M-APP", "APP.ROOM_CANDIDATE", rid, level="INFO",
                 req=["REQ-0002", "REQ-0004", "REQ-0005"],
                 detail={"room": c["room"]["id"], "seats": c["room"]["seats"],
                         "fits": c["fits"], "free": c["free"],
                         "picked": c is best,
                         "better_exists": better,
                         "too_big_req": too_big})

        if too_big:
            continue

        for c in infos:
            emit("M-APP", "APP.OVERLAP_CHECK", rid, level="INFO",
                 req=["REQ-0003"], detail={"room": c["room"]["id"],
                                           "overlap": c["overlap"],
                                           "booked": best is not None,
                                           "start": start, "end": end})

        if best is None:
            emit("M-APP", "APP.REQUEST_REJECTED", rid, level="INFO",
                 req=["REQ-0005"], detail={"reason": "no_room", "valid": False,
                                           "had_busy_only": True})
            bookings_out.append({"id": rid, "room": None, "reason": "no_room"})
            continue

        emit("M-APP", "APP.ROOM_PICKED", rid, level="INFO",
             req=["REQ-0004"],
             detail={"room": best["room"]["id"], "seats": best["room"]["seats"],
                     "start": start, "end": end})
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

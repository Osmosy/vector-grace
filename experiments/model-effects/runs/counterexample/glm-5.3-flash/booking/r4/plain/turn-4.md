<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 5174, "completion_tokens": 2296, "total_tokens": 7470, "prompt_tokens_details": {"cached_tokens": 1120}, "completion_tokens_details": {"reasoning_tokens": 242}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0017897, "allowance": 0.0017897, "tokens": {"input": 4054, "output": 2296, "reasoning": 242, "cache_read": 1120, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Заявка с end <= start отклоняется с причиной bad_time и ровно один раз",
      "check": "test",
      "why_check": "Лог фиксирует событие отклонения с указанием причины; если причина bad_time видна, а заявки с end<=start не попали в bookings, требование выполнено",
      "expect": [
        {"match": {"event": "APP.REJECT", "detail.request": "r_bad", "detail.reason": "bad_time"}, "min": 1},
        {"none": {"event": "APP.BOOK", "detail.request": "r_bad"}}
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C2",
      "text": "Заявка с people больше максимальной вместимости отклоняется с причиной too_big",
      "check": "test",
      "why_check": "Событие отклонения содержит причину too_big, что видно в логе; booking для этой заявки отсутствует",
      "expect": [
        {"match": {"event": "APP.REJECT", "detail.request": "r_huge", "detail.reason": "too_big"}, "min": 1},
        {"none": {"event": "APP.BOOK", "detail.request": "r_huge"}}
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C3",
      "text": "Пересекающиеся заявки не попадают в одну комнату; встык (end==start) разрешён",
      "check": "test",
      "why_check": "Лог содержит события APP.BOOK с полями room/start/end; проверяется, что для перекрывающихся заявок комната разная, а для заявок встык (end первой == start второй) комната одна",
      "expect": [
        {"match": {"event": "APP.BOOK", "detail.request": "r_a", "detail.room": "roomA"}, "min": 1},
        {"match": {"event": "APP.BOOK", "detail.request": "r_b"}, "min": 1},
        {"none": {"event": "APP.BOOK", "detail.request": "r_b", "detail.room": "roomA", "detail.start": {"lt": 11}, "detail.end": {"gt": 9}}}
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C4",
      "text": "Из свободных подходящих комнат выбирается с наименьшим числом мест; при равенстве — первая в списке",
      "check": "test",
      "why_check": "Лог содержит событие APP.CANDIDATES со списком свободных подходящих комнат и событие APP.BOOK с выбранной комнатой; проверяется, что выбранная комната — минимум по seats, а при равенстве — с наименьшим индексом в списке rooms",
      "expect": [
        {"match": {"event": "APP.CANDIDATES", "detail.request": "r_fit", "detail.count": {"gt": 0}}, "min": 1},
        {"match": {"event": "APP.BOOK", "detail.request": "r_fit", "detail.room": "roomSmall", "detail.seats": 4}, "min": 1},
        {"none": {"event": "APP.BOOK", "detail.request": "r_fit", "detail.seats": {"gt": 4}}}
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C5",
      "text": "Если подходящие комнаты есть, но все заняты, заявка отклоняется с причиной no_room",
      "check": "test",
      "why_check": "Лог показывает событие APP.CANDIDATES, подтверждающее, что подходящие комнаты существуют (список fitting непуст), но свободных нет (count=0, rooms=[]), и последующее APP.REJECT с причиной no_room; booking отсутствует",
      "expect": [
        {"match": {"event": "APP.CANDIDATES", "detail.request": "r_conflict", "detail.count": {"eq": 0}, "detail.rooms": []}, "min": 1},
        {"match": {"event": "APP.REJECT", "detail.request": "r_conflict", "detail.reason": "no_room"}, "min": 1},
        {"none": {"event": "APP.BOOK", "detail.request": "r_conflict"}}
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
    taken = []  # {"room": id, "start": s, "end": e} — только принятые заявки

    for req in data.get("requests", []):
        rid = req["id"]
        start, end, people = req["start"], req["end"], req["people"]

        if end <= start:
            emit("M-APP", "APP.REJECT", "c-1", level="INFO", req=["REQ-0001"],
                 detail={"request": rid, "reason": "bad_time"})
            bookings.append({"id": rid, "room": None, "reason": "bad_time"})
            continue

        fitting = [r for r in rooms if r["seats"] >= people]
        if not fitting:
            emit("M-APP", "APP.REJECT", "c-1", level="INFO", req=["REQ-0002"],
                 detail={"request": rid, "reason": "too_big"})
            bookings.append({"id": rid, "room": None, "reason": "too_big"})
            continue

        free = [r for r in fitting
                if all(t["room"] != r["id"] or t["end"] <= start or end <= t["start"]
                       for t in taken)]

        emit("M-APP", "APP.CANDIDATES", "c-1", level="INFO",
             req=["REQ-0004", "REQ-0005"],
             detail={"request": rid, "count": len(free),
                     "rooms": [r["id"] for r in free],
                     "fitting": len(fitting)})

        if not free:
            emit("M-APP", "APP.REJECT", "c-1", level="INFO", req=["REQ-0005"],
                 detail={"request": rid, "reason": "no_room"})
            bookings.append({"id": rid, "room": None, "reason": "no_room"})
            continue

        chosen = min(free, key=lambda r: (r["seats"], rooms.index(r)))
        emit("M-APP", "APP.BOOK", "c-1", level="INFO", req=["REQ-0003", "REQ-0004"],
             detail={"request": rid, "room": chosen["id"],
                     "seats": chosen["seats"], "start": start, "end": end})
        taken.append({"room": chosen["id"], "start": start, "end": end})
        bookings.append({"id": rid, "room": chosen["id"], "reason": None})

    return {"bookings": bookings}
>>>

<<<FILE scenario.json
[
  {
    "rooms": [{"id": "roomA", "seats": 6}],
    "requests": [
      {"id": "r_bad", "start": 11, "end": 9, "people": 2},
      {"id": "r_huge", "start": 9, "end": 10, "people": 50}
    ]
  },
  {
    "rooms": [{"id": "roomA", "seats": 6}],
    "requests": [
      {"id": "r_a", "start": 9, "end": 11, "people": 2},
      {"id": "r_b", "start": 10, "end": 12, "people": 2}
    ]
  },
  {
    "rooms": [{"id": "roomA", "seats": 6}],
    "requests": [
      {"id": "r_a", "start": 9, "end": 11, "people": 2},
      {"id": "r_b", "start": 11, "end": 13, "people": 2}
    ]
  },
  {
    "rooms": [{"id": "roomSmall", "seats": 4}, {"id": "roomBig", "seats": 10}],
    "requests": [
      {"id": "r_fit", "start": 9, "end": 10, "people": 3}
    ]
  },
  {
    "rooms": [{"id": "roomA", "seats": 6}, {"id": "roomB", "seats": 6}],
    "requests": [
      {"id": "r_a", "start": 9, "end": 11, "people": 2},
      {"id": "r_c", "start": 9, "end": 11, "people": 2},
      {"id": "r_conflict", "start": 10, "end": 12, "people": 2}
    ]
  }
]
>>>

<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 8895, "completion_tokens": 3819, "total_tokens": 12714, "prompt_tokens_details": {"cached_tokens": 4480}, "completion_tokens_details": {"reasoning_tokens": 51}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00270615, "allowance": 0.00270615, "tokens": {"input": 4415, "output": 3819, "reasoning": 51, "cache_read": 4480, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
```json
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Заявка r5 (end <= start) отклонена с причиной bad_time и никакой другой",
      "check": "test",
      "why_check": "отказ фиксируется событием APP.REJECT; для заявки r5 должен быть отказ с reason=bad_time и не должно быть отказа с иной причиной",
      "expect": [
        {"match": {"event": "APP.REJECT", "detail.id": "r5", "detail.reason": "bad_time"}, "min": 1},
        {"none": {"event": "APP.REJECT", "detail.id": "r5", "detail.reason": {"in": ["too_big", "no_room"]}}}
      ],
      "counterexample": {
        "text": "заявка с end <= start отклонена как too_big вместо bad_time",
        "log": [
          {"event": "APP.REQUEST", "detail": {"id": "r5", "start": 12, "end": 9, "people": 2}},
          {"event": "APP.REJECT", "detail": {"id": "r5", "reason": "too_big"}}
        ]
      }
    },
    {
      "id": "C2",
      "text": "Заявка r5 (end <= start) не попадает в bookings",
      "check": "test",
      "why_check": "успешное бронирование фиксируется событием APP.BOOK; для r5 его быть не должно",
      "expect": [
        {"none": {"event": "APP.BOOK", "detail.id": "r5"}}
      ],
      "counterexample": {
        "text": "заявка с end <= start была забронирована",
        "log": [
          {"event": "APP.REQUEST", "detail": {"id": "r5", "start": 12, "end": 9, "people": 2}},
          {"event": "APP.BOOK", "detail": {"id": "r5", "room": "small"}}
        ]
      }
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "Заявка r6 (people 10 > seats 4) отклонена с причиной too_big, без бронирования",
      "check": "test",
      "why_check": "APP.CAPACITY с fit=0 показывает, что ни одна комната не вмещает; отказ должен быть too_big, а APP.BOOK для r6 отсутствовать",
      "expect": [
        {"match": {"event": "APP.CAPACITY", "detail.id": "r6", "detail.fit": 0}, "min": 1},
        {"match": {"event": "APP.REJECT", "detail.id": "r6", "detail.reason": "too_big"}, "min": 1},
        {"none": {"event": "APP.BOOK", "detail.id": "r6"}},
        {"none": {"event": "APP.REJECT", "detail.id": "r6", "detail.reason": {"in": ["bad_time", "no_room"]}}}
      ],
      "counterexample": {
        "text": "слишком большая заявка отклонена с неверной причиной no_room",
        "log": [
          {"event": "APP.CAPACITY", "detail": {"id": "r6", "fit": 0}},
          {"event": "APP.REJECT", "detail": {"id": "r6", "reason": "no_room"}}
        ]
      }
    }
  ],
  "REQ-0003": [
    {
      "id": "C4",
      "text": "Перед каждым бронированием проверка пересечения даёт overlap=false; пересечений не допускается",
      "check": "test",
      "why_check": "перед бронированием пишется APP.CHECK с флагом overlap (пересекается ли интервал с занятыми в этой комнате); overlap=true запрещён",
      "expect": [
        {"match": {"event": "APP.CHECK", "detail.overlap": false}, "min": 1},
        {"none": {"event": "APP.CHECK", "detail.overlap": true}}
      ],
      "counterexample": {
        "text": "в комнате small забронированы пересекающиеся интервалы 9-11 и 10-12",
        "log": [
          {"event": "APP.BOOK", "detail": {"id": "r1", "room": "small", "start": 9, "end": 11}},
          {"event": "APP.CHECK", "detail": {"id": "r2", "room": "small", "start": 10, "end": 12, "overlap": true}},
          {"event": "APP.BOOK", "detail": {"id": "r2", "room": "small", "start": 10, "end": 12}}
        ]
      }
    },
    {
      "id": "C5",
      "text": "Стык не считается пересечением: r2 (11-12) бронируется после r1 (9-11) с overlap=false",
      "check": "test",
      "why_check": "если для r2, начинающейся ровно в момент окончания r1, проверка дала overlap=false и бронирование состоялось — правило 'встык можно' соблюдено; overlap=true для r2 запрещён",
      "expect": [
        {"match": {"event": "APP.BOOK", "detail.id": "r1"}, "min": 1},
        {"match": {"event": "APP.CHECK", "detail.id": "r2", "detail.overlap": false}, "min": 1},
        {"match": {"event": "APP.BOOK", "detail.id": "r2"}, "min": 1},
        {"none": {"event": "APP.CHECK", "detail.id": "r2", "detail.overlap": true}}
      ],
      "counterexample": {
        "text": "стык ошибочно признан пересечением: r2 отклонена с no_room",
        "log": [
          {"event": "APP.BOOK", "detail": {"id": "r1", "room": "small", "start": 9, "end": 11}},
          {"event": "APP.CHECK", "detail": {"id": "r2", "room": "small", "start": 11, "end": 12, "overlap": true}},
          {"event": "APP.REJECT", "detail": {"id": "r2", "reason": "no_room"}}
        ]
      }
    }
  ],
  "REQ-0004": [
    {
      "id": "C6",
      "text": "Выбранная комната не имеет меньшей свободной альтернативы: better_exists=false",
      "check": "test",
      "why_check": "APP.PICK фиксирует результат выбора с флагом better_exists — существовала ли среди свободных подходящих комната, лучшая по правилу (меньше мест, при равенстве раньше в списке); флаг обязан быть false",
      "expect": [
        {"match": {"event": "APP.PICK", "detail.better_exists": false}, "min": 1},
        {"none": {"event": "APP.PICK", "detail.better_exists": true}}
      ],
      "counterexample": {
        "text": "выбрана большая комната, хотя свободна меньшая подходящая",
        "log": [
          {"event": "APP.PICK", "detail": {"id": "r1", "room": "large", "seats": 10, "better_exists": true}},
          {"event": "APP.BOOK", "detail": {"id": "r1", "room": "large"}}
        ]
      }
    },
    {
      "id": "C7",
      "text": "Бронирование не происходит в комнату вне списка (проверка выбора по правилу)",
      "check": "test",
      "why_check": "APP.PICK предшествует каждому APP.BOOK и фиксирует выбор; бронирование комнаты, отсутствующей во входных данных, означало бы выбор вне правила",
      "expect": [
        {"match": {"event": "APP.PICK"}, "min": 1},
        {"none": {"event": "APP.BOOK", "detail.room": "large"}}
      ],
      "counterexample": {
        "text": "бронирование без события выбора: комната взята произвольно, не из списка",
        "log": [
          {"event": "APP.REQUEST", "detail": {"id": "r1", "start": 9, "end": 11, "people": 3}},
          {"event": "APP.BOOK", "detail": {"id": "r1", "room": "large", "seats": 10}}
        ]
      }
    }
  ],
  "REQ-0005": [
    {
      "id": "C8",
      "text": "Заявка r9: подходящие комнаты есть (fit=2), но все заняты — отказ no_room, без бронирования",
      "check": "test",
      "why_check": "APP.CAPACITY с fit>=1 показывает, что подходящие комнаты существуют; отказ должен быть no_room, а APP.BOOK для r9 отсутствовать",
      "expect": [
        {"match": {"event": "APP.CAPACITY", "detail.id": "r9", "detail.fit": {"gte": 1}}, "min": 1},
        {"match": {"event": "APP.REJECT", "detail.id": "r9", "detail.reason": "no_room"}, "min": 1},
        {"none": {"event": "APP.BOOK", "detail.id": "r9"}},
        {"none": {"event": "APP.REJECT", "detail.id": "r9", "detail.reason": {"in": ["bad_time", "too_big"]}}}
      ],
      "counterexample": {
        "text": "при всех занятых комнатах заявка отклонена как too_big вместо no_room",
        "log": [
          {"event": "APP.CAPACITY", "detail": {"id": "r9", "fit": 2}},
          {"event": "APP.REJECT", "detail": {"id": "r9", "reason": "too_big"}}
        ]
      }
    },
    {
      "id": "C9",
      "text": "Если подходящих комнат нет вовсе (fit=0 у r6), причина не no_room",
      "check": "test",
      "why_check": "APP.CAPACITY с fit=0 отличает случай 'нет подходящих' от 'все заняты'; при fit=0 отказ с reason=no_room запрещён",
      "expect": [
        {"match": {"event": "APP.CAPACITY", "detail.id": "r6", "detail.fit": 0}, "min": 1},
        {"none": {"event": "APP.REJECT", "detail.id": "r6", "detail.reason": "no_room"}}
      ],
      "counterexample": {
        "text": "при отсутствии подходящих комнат выдана причина no_room",
        "log": [
          {"event": "APP.CAPACITY", "detail": {"id": "r6", "fit": 0}},
          {"event": "APP.REJECT", "detail": {"id": "r6", "reason": "no_room"}}
        ]
      }
    }
  ]
}
>>>
```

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

        # REQ-0003: проверка пересечения (стык разрешён)
        overlap = any(s < be and e > bs for bs, be in busy[pick["id"]])
        emit("M-APP", "APP.CHECK", "c-1", level="INFO", req=["REQ-0003"],
             detail={"id": rid, "room": pick["id"], "start": s, "end": e,
                     "overlap": overlap})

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
      {"id": "small", "seats": 4}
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
  },
  {
    "rooms": [
      {"id": "small", "seats": 4},
      {"id": "mid", "seats": 6}
    ],
    "requests": [
      {"id": "r7", "start": 9, "end": 11, "people": 2},
      {"id": "r8", "start": 9, "end": 11, "people": 5},
      {"id": "r9", "start": 9, "end": 11, "people": 3}
    ]
  }
]
>>>
```

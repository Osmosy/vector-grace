<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 903, "completion_tokens": 2335, "total_tokens": 3238, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 560}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00130295, "allowance": 0.00130295, "tokens": {"input": 903, "output": 2335, "reasoning": 560, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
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
      "why_check": "в логе первая заявка забронирована, вторая отклонена с no_room; бронирования второй в той же комнате нет",
      "expect": [
        {"match": {"event": "APP.BOOKED", "detail.request_id": "a", "detail.room": "small"}, "min": 1},
        {"match": {"event": "APP.REQUEST.REJECTED", "detail.request_id": "b", "detail.reason": "no_room"}, "min": 1},
        {"none": {"event": "APP.BOOKED", "detail.request_id": "b"}}
      ],
      "counterexample": {
        "text": "заявка b (10-12) забронирована в ту же комнату, где уже идёт a (9-11) — пересечение",
        "log": [
          {"event": "APP.BOOKED", "detail": {"request_id": "a", "room": "small", "start": 9, "end": 11}},
          {"event": "APP.BOOKED", "detail": {"request_id": "b", "room": "small", "start": 10, "end": 12}}
        ]
      }
    },
    {
      "id": "C3b",
      "text": "Заявки встык (end одной = start другой) допускаются в одну комнату",
      "check": "test",
      "why_check": "обе заявки забронированы в одну комнату, ни одна не отклонена",
      "expect": [
        {"match": {"event": "APP.BOOKED", "detail.request_id": "a", "detail.room": "small"}, "min": 1},
        {"match": {"event": "APP.BOOKED", "detail.request_id": "b", "detail.room": "small"}, "min": 1},
        {"none": {"event": "APP.REQUEST.REJECTED"}}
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
        {"match": {"event": "APP.BOOKED", "detail.request_id": "a", "detail.room": "small"}, "min": 1},
        {"match": {"event": "APP.REQUEST.REJECTED", "detail.request_id": "b", "detail.reason": "no_room"}, "min": 1},
        {"none": {"event": "APP.BOOKED", "detail.request_id": "b"}},
        {"none": {"event": "APP.REQUEST.REJECTED", "detail.request_id": "b", "detail.reason": {"ne": "no_room"}}}
      ],
      "counterexample": {
        "text": "заявка b забронирована поверх занятой комнаты вместо отклонения с no_room",
        "log": [
          {"event": "APP.BOOKED", "detail": {"request_id": "a", "room": "small", "start": 9, "end": 11}},
          {"event": "APP.BOOKED", "detail": {"request_id": "b", "room": "small", "start": 9, "end": 10}}
        ]
      }
    }
  ]
}
>>>

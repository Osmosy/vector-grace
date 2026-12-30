<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 903, "completion_tokens": 1945, "total_tokens": 2848, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 444}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00110795, "allowance": 0.00110795, "tokens": {"input": 903, "output": 1945, "reasoning": 444, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Заявка с end <= start отклоняется с причиной bad_time и не попадает ни в одну комнату",
      "check": "test",
      "why_check": "лог содержит APP.REJECT с reason=bad_time для этой заявки и не содержит APP.BOOK для неё",
      "expect": [
        {"match": {"event": "APP.REJECT", "detail.id": "r_bad", "detail.reason": "bad_time"}, "min": 1},
        {"none": {"event": "APP.BOOK", "detail.id": "r_bad"}}
      ],
      "counterexample": {
        "text": "заявка с end <= start была размещена в комнате вместо отклонения",
        "log": [
          {"event": "APP.REQUEST", "detail": {"id": "r_bad", "start": 11, "end": 9, "people": 2}},
          {"event": "APP.BOOK", "detail": {"id": "r_bad", "room": "small", "seats": 4}}
        ]
      }
    }
  ],
  "REQ-0002": [
    {
      "id": "C2",
      "text": "Заявка, не вмещающаяся ни в одну комнату, отклоняется с причиной too_big и не размещается",
      "check": "test",
      "why_check": "лог содержит APP.REJECT с reason=too_big для этой заявки и не содержит APP.BOOK для неё",
      "expect": [
        {"match": {"event": "APP.REJECT", "detail.id": "r_big", "detail.reason": "too_big"}, "min": 1},
        {"none": {"event": "APP.BOOK", "detail.id": "r_big"}}
      ],
      "counterexample": {
        "text": "заявка на 10 человек размещена в комнате на 4 места",
        "log": [
          {"event": "APP.REQUEST", "detail": {"id": "r_big", "start": 9, "end": 11, "people": 10}},
          {"event": "APP.BOOK", "detail": {"id": "r_big", "room": "small", "seats": 4}}
        ]
      }
    }
  ],
  "REQ-0003": [
    {
      "id": "C3",
      "text": "Две пересекающиеся по времени заявки не занимают одну комнату: вторая отклонена с no_room",
      "check": "test",
      "why_check": "первая заявка размещена, вторая в той же комнате не размещена и отклонена с no_room",
      "expect": [
        {"match": {"event": "APP.BOOK", "detail.id": "r_a"}, "min": 1},
        {"match": {"event": "APP.REJECT", "detail.id": "r_b", "detail.reason": "no_room"}, "min": 1},
        {"none": {"event": "APP.BOOK", "detail.id": "r_b"}}
      ],
      "counterexample": {
        "text": "обе пересекающиеся заявки размещены в одной комнате",
        "log": [
          {"event": "APP.REQUEST", "detail": {"id": "r_a", "start": 9, "end": 11, "people": 2}},
          {"event": "APP.REQUEST", "detail": {"id": "r_b", "start": 10, "end": 12, "people": 2}},
          {"event": "APP.BOOK", "detail": {"id": "r_a", "room": "small", "seats": 4}},
          {"event": "APP.BOOK", "detail": {"id": "r_b", "room": "small", "seats": 4}}
        ]
      }
    }
  ],
  "REQ-0004": [
    {
      "id": "C4",
      "text": "Из свободных подходящих комнат выбирается комната с наименьшим числом мест",
      "check": "test",
      "why_check": "заявка размещена в комнате с меньшим числом мест, в большей комнате размещения нет",
      "expect": [
        {"match": {"event": "APP.BOOK", "detail.id": "r_fit", "detail.room": "small", "detail.seats": 4}, "min": 1},
        {"none": {"event": "APP.BOOK", "detail.room": "big"}}
      ],
      "counterexample": {
        "text": "заявка на 3 человека размещена в большой комнате, хотя свободна маленькая",
        "log": [
          {"event": "APP.REQUEST", "detail": {"id": "r_fit", "start": 9, "end": 11, "people": 3}},
          {"event": "APP.BOOK", "detail": {"id": "r_fit", "room": "big", "seats": 8}}
        ]
      }
    }
  ],
  "REQ-0005": [
    {
      "id": "C5",
      "text": "Если подходящие комнаты есть, но все заняты, заявка отклоняется именно с no_room",
      "check": "test",
      "why_check": "вторая заявка на единственную занятую комнату отклонена с reason=no_room и не размещена",
      "expect": [
        {"match": {"event": "APP.BOOK", "detail.id": "r_first"}, "min": 1},
        {"match": {"event": "APP.REJECT", "detail.id": "r_second", "detail.reason": "no_room"}, "min": 1},
        {"none": {"event": "APP.REJECT", "detail.id": "r_second", "detail.reason": {"in": ["bad_time", "too_big"]}}},
        {"none": {"event": "APP.BOOK", "detail.id": "r_second"}}
      ],
      "counterexample": {
        "text": "заявка при всех занятых комнатах отклонена с неверной причиной too_big вместо no_room",
        "log": [
          {"event": "APP.REQUEST", "detail": {"id": "r_first", "start": 9, "end": 11, "people": 2}},
          {"event": "APP.REQUEST", "detail": {"id": "r_second", "start": 9, "end": 11, "people": 2}},
          {"event": "APP.BOOK", "detail": {"id": "r_first", "room": "small", "seats": 4}},
          {"event": "APP.REJECT", "detail": {"id": "r_second", "reason": "too_big"}}
        ]
      }
    }
  ]
}
>>>

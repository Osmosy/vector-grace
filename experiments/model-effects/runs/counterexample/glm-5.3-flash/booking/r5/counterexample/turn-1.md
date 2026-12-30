<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 903, "completion_tokens": 2374, "total_tokens": 3277, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 685}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00132245, "allowance": 0.00132245, "tokens": {"input": 903, "output": 2374, "reasoning": 685, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Заявка с end <= start отклоняется с причиной bad_time и не получает комнаты",
      "check": "test",
      "why_check": "в логе видна запись отклонения с причиной bad_time; запись BOOK для такой заявки отсутствует, а отклонения с другими причинами в этом тесте не возникают",
      "expect": [
        {"match": {"event": "APP.REJECT", "detail.reason": "bad_time"}, "min": 1},
        {"none": {"event": "APP.REJECT", "detail.reason": {"in": ["too_big", "no_room"]}}},
        {"none": {"event": "APP.BOOK"}}
      ],
      "counterexample": {
        "text": "заявка с end <= start отклонена с неверной причиной too_big (или не отклонена вовсе)",
        "log": [
          {"event": "APP.REQUEST", "detail": {"id": "r1", "start": 11, "end": 9, "people": 3}},
          {"event": "APP.REJECT", "detail": {"id": "r1", "reason": "too_big"}}
        ]
      }
    }
  ],
  "REQ-0002": [
    {
      "id": "C2",
      "text": "Заявка, не вмещающаяся ни в одну комнату по числу людей, отклоняется с причиной too_big",
      "check": "test",
      "why_check": "в логе видны проверка вместимости (APP.CAPACITY с fits=false) и отклонение именно с причиной too_big; отклонения с причинами bad_time/no_room в этом тесте отсутствуют",
      "expect": [
        {"match": {"event": "APP.CAPACITY", "detail.fits": false}, "min": 1},
        {"match": {"event": "APP.REJECT", "detail.reason": "too_big"}, "min": 1},
        {"none": {"event": "APP.REJECT", "detail.reason": {"in": ["bad_time", "no_room"]}}}
      ],
      "counterexample": {
        "text": "заявка больше любой комнаты отклонена как no_room вместо too_big",
        "log": [
          {"event": "APP.REQUEST", "detail": {"id": "r1", "start": 9, "end": 11, "people": 10}},
          {"event": "APP.CAPACITY", "detail": {"id": "r1", "people": 10, "max_seats": 4, "fits": false}},
          {"event": "APP.REJECT", "detail": {"id": "r1", "reason": "no_room"}}
        ]
      }
    }
  ],
  "REQ-0003": [
    {
      "id": "C3",
      "text": "Пересекающиеся заявки не попадают в одну комнату; встык (end == start) разрешён",
      "check": "test",
      "why_check": "решатель логирует APP.OVERLAP при каждой попытке поставить заявку в занятый интервал; в корректном прогоне таких записей нет, при этом обе стыковые заявки размещены",
      "expect": [
        {"match": {"event": "APP.BOOK"}, "min": 2},
        {"none": {"event": "APP.OVERLAP"}}
      ],
      "counterexample": {
        "text": "вторая заявка поставлена в комнату поверх уже занятого интервала — в логе фиксируется пересечение",
        "log": [
          {"event": "APP.REQUEST", "detail": {"id": "r1", "start": 9, "end": 11, "people": 3}},
          {"event": "APP.BOOK", "detail": {"id": "r1", "room": "small", "seats": 4}},
          {"event": "APP.REQUEST", "detail": {"id": "r2", "start": 10, "end": 12, "people": 3}},
          {"event": "APP.OVERLAP", "detail": {"id": "r2", "room": "small", "busy_start": 9, "busy_end": 11}},
          {"event": "APP.BOOK", "detail": {"id": "r2", "room": "small", "seats": 4}}
        ]
      }
    }
  ],
  "REQ-0004": [
    {
      "id": "C4",
      "text": "Из свободных подходящих комнат выбирается наименьшая по числу мест; при равенстве — первая в списке",
      "check": "test",
      "why_check": "решатель помечает каждое размещение флагом minimal (выбранная комната — минимум среди свободных подходящих, при равенстве — с наименьшим индексом) и логирует пропуски больших свободных комнат",
      "expect": [
        {"match": {"event": "APP.SELECT", "detail.minimal": true}, "min": 1},
        {"none": {"event": "APP.SELECT", "detail.minimal": false}},
        {"none": {"event": "APP.SKIP", "detail.why": "smaller_free_available"}}
      ],
      "counterexample": {
        "text": "выбрана большая комната, хотя свободна и подходит меньшая — флаг minimal ложен и зафиксирован пропуск меньшей",
        "log": [
          {"event": "APP.REQUEST", "detail": {"id": "r1", "start": 9, "end": 11, "people": 3}},
          {"event": "APP.SKIP", "detail": {"id": "r1", "room": "small", "seats": 4, "why": "smaller_free_available"}},
          {"event": "APP.SELECT", "detail": {"id": "r1", "room": "large", "seats": 10, "minimal": false}}
        ]
      }
    }
  ],
  "REQ-0005": [
    {
      "id": "C5",
      "text": "Если подходящие комнаты есть, но все заняты, заявка отклоняется с причиной no_room",
      "check": "test",
      "why_check": "в логе виден список подходящих комнат (suitable >= 1) при отсутствии свободных и отклонение именно с причиной no_room; отклонения too_big/bad_time в этом тесте отсутствуют",
      "expect": [
        {"match": {"event": "APP.CANDIDATES", "detail.suitable": {"gte": 1}, "detail.free": 0}, "min": 1},
        {"match": {"event": "APP.REJECT", "detail.reason": "no_room"}, "min": 1},
        {"none": {"event": "APP.REJECT", "detail.reason": {"in": ["bad_time", "too_big"]}}}
      ],
      "counterexample": {
        "text": "при занятых подходящих комнатах отклонение выдано как too_big вместо no_room",
        "log": [
          {"event": "APP.REQUEST", "detail": {"id": "r2", "start": 9, "end": 11, "people": 3}},
          {"event": "APP.CANDIDATES", "detail": {"id": "r2", "suitable": 1, "free": 0}},
          {"event": "APP.REJECT", "detail": {"id": "r2", "reason": "too_big"}}
        ]
      }
    }
  ]
}
>>>

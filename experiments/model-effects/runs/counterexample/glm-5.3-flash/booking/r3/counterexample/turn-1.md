<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 903, "completion_tokens": 3237, "total_tokens": 4140, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 1427}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00175395, "allowance": 0.00175395, "tokens": {"input": 903, "output": 3237, "reasoning": 1427, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Заявка с end <= start отклоняется с причиной bad_time и не получает комнаты",
      "check": "test",
      "why_check": "лог фиксирует APP.REJECT с detail.reason=bad_time и detail.bad_time=true; ни одной APP.BOOK с флагом bad_time=true быть не должно",
      "expect": [
        {"match": {"event": "APP.REJECT", "detail.reason": "bad_time", "detail.bad_time": true}, "min": 1},
        {"none": {"event": "APP.BOOK", "detail.bad_time": true}}
      ],
      "counterexample": {
        "text": "заявка с end=9, start=11 получила комнату вместо отказа",
        "log": [
          {"event": "APP.REQUEST", "detail": {"id": "r1", "start": 11, "end": 9, "people": 3}},
          {"event": "APP.BOOK", "detail": {"id": "r1", "room": "small", "seats": 4, "bad_time": true, "overlap": false, "not_min": false, "people_gt_cap": false}}
        ]
      }
    }
  ],
  "REQ-0002": [
    {
      "id": "C2",
      "text": "Если людей больше, чем мест в самой большой комнате, заявка отклоняется с too_big",
      "check": "test",
      "why_check": "лог содержит APP.REJECT с reason=too_big;_booking с people_gt_cap=true запрещён",
      "expect": [
        {"match": {"event": "APP.REJECT", "detail.reason": "too_big", "detail.people_gt_cap": true}, "min": 1},
        {"none": {"event": "APP.BOOK", "detail.people_gt_cap": true}}
      ],
      "counterexample": {
        "text": "заявку на 10 человек посадили в комнату на 4 места",
        "log": [
          {"event": "APP.REQUEST", "detail": {"id": "r2", "start": 9, "end": 11, "people": 10}},
          {"event": "APP.BOOK", "detail": {"id": "r2", "room": "small", "seats": 4, "bad_time": false, "overlap": false, "not_min": false, "people_gt_cap": true}}
        ]
      }
    }
  ],
  "REQ-0003": [
    {
      "id": "C3",
      "text": "Две заявки в одной комнате не пересекаются; стык (end==start) разрешён",
      "check": "test",
      "why_check": "при каждой попытке размещения код проверяет пересечения и пишет APP.OVERLAP при конфликте; в корректном прогоне таких записей нет, а у всех APP.BOOK флаг overlap=false",
      "expect": [
        {"match": {"event": "APP.BOOK", "detail.overlap": false}, "min": 1},
        {"none": {"event": "APP.OVERLAP"}},
        {"none": {"event": "APP.BOOK", "detail.overlap": true}}
      ],
      "counterexample": {
        "text": "вторую заявку посадили в занятую комнату с пересечением 10-11 против 9-11",
        "log": [
          {"event": "APP.REQUEST", "detail": {"id": "r1", "start": 9, "end": 11, "people": 3}},
          {"event": "APP.REQUEST", "detail": {"id": "r2", "start": 10, "end": 11, "people": 3}},
          {"event": "APP.BOOK", "detail": {"id": "r1", "room": "small", "seats": 4, "bad_time": false, "overlap": false, "not_min": false, "people_gt_cap": false}},
          {"event": "APP.OVERLAP", "detail": {"id": "r2", "room": "small", "other": "r1"}},
          {"event": "APP.BOOK", "detail": {"id": "r2", "room": "small", "seats": 4, "bad_time": false, "overlap": true, "not_min": false, "people_gt_cap": false}}
        ]
      }
    }
  ],
  "REQ-0004": [
    {
      "id": "C4",
      "text": "Из свободных подходящих выбирается комната с наименьшим числом мест; при равенстве — первая в списке",
      "check": "test",
      "why_check": "для каждой заявки лог содержит APP.CAND по каждой подходящей комнате с флагами free/chosen/beaten; chosen=true и beaten=false означает, что среди свободных подходящих нет комнаты с меньшим числом мест и нет равной по местам, но более ранней в списке",
      "expect": [
        {"match": {"event": "APP.CAND", "detail.chosen": true, "detail.free": true, "detail.beaten": false}, "min": 1},
        {"none": {"event": "APP.CAND", "detail.chosen": true, "detail.beaten": true}},
        {"none": {"event": "APP.BOOK", "detail.not_min": true}}
      ],
      "counterexample": {
        "text": "выбрана большая комната big (10 мест), хотя свободная small (4 места) тоже подходила",
        "log": [
          {"event": "APP.REQUEST", "detail": {"id": "r1", "start": 9, "end": 11, "people": 3}},
          {"event": "APP.CAND", "detail": {"id": "r1", "room": "small", "seats": 4, "free": true, "chosen": false, "beaten": false}},
          {"event": "APP.CAND", "detail": {"id": "r1", "room": "big", "seats": 10, "free": true, "chosen": true, "beaten": true}},
          {"event": "APP.BOOK", "detail": {"id": "r1", "room": "big", "seats": 10, "bad_time": false, "overlap": false, "not_min": true, "people_gt_cap": false}}
        ]
      }
    }
  ],
  "REQ-0005": [
    {
      "id": "C5",
      "text": "Если подходящие комнаты есть, но все заняты в это время, заявка отклоняется с no_room",
      "check": "test",
      "why_check": "запись APP.REJECT с reason=no_room содержит detail.fitting_free (число свободных подходящих) и detail.fitting_busy; отказ валиден только при fitting_free=0 и fitting_busy>=1",
      "expect": [
        {"match": {"event": "APP.REJECT", "detail.reason": "no_room", "detail.fitting_free": 0, "detail.fitting_busy": {"gte": 1}}, "min": 1},
        {"none": {"event": "APP.REJECT", "detail.reason": "no_room", "detail.fitting_free": {"gte": 1}}}
      ],
      "counterexample": {
        "text": "заявку отклонили с no_room, хотя свободная подходящая комната была",
        "log": [
          {"event": "APP.REQUEST", "detail": {"id": "r1", "start": 9, "end": 11, "people": 3}},
          {"event": "APP.CAND", "detail": {"id": "r1", "room": "small", "seats": 4, "free": true, "chosen": false, "beaten": false}},
          {"event": "APP.REJECT", "detail": {"id": "r1", "reason": "no_room", "fitting_free": 1, "fitting_busy": 0}}
        ]
      }
    }
  ]
}
>>>


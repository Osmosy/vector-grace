<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 903, "completion_tokens": 2738, "total_tokens": 3641, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 350}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00150445, "allowance": 0.00150445, "tokens": {"input": 903, "output": 2738, "reasoning": 350, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
```json
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Заявка с end <= start отклонена с причиной bad_time, и только с ней",
      "check": "test",
      "why_check": "при отклонении в лог пишется APP.REJECT с detail.reason; проверяем, что для такой заявки есть ровно отказ с reason=bad_time и нет ни бронирования, ни другого отказа",
      "expect": [
        {"match": {"event": "APP.REJECT", "detail.reason": "bad_time"}, "min": 1},
        {"none": {"event": "APP.REJECT", "detail.reason": {"in": ["too_big", "no_room"]}}},
        {"none": {"event": "APP.BOOK"}}
      ],
      "counterexample": {
        "text": "заявка с end <= start отклонена как too_big вместо bad_time",
        "log": [
          {"event": "APP.REQUEST", "detail": {"id": "r1", "start": 11, "end": 9, "people": 2}},
          {"event": "APP.REJECT", "detail": {"id": "r1", "reason": "too_big"}}
        ]
      }
    },
    {
      "id": "C2",
      "text": "Заявка с end <= start не попадает в bookings",
      "check": "test",
      "why_check": "успешное бронирование фиксируется событием APP.BOOK; его отсутствие для bad_time-заявки доказывает отказ",
      "expect": [
        {"none": {"event": "APP.BOOK", "detail.id": {"exists": true}}}
      ],
      "counterexample": {
        "text": "заявка с end <= start была забронирована",
        "log": [
          {"event": "APP.REQUEST", "detail": {"id": "r1", "start": 11, "end": 9, "people": 2}},
          {"event": "APP.BOOK", "detail": {"id": "r1", "room": "small"}}
        ]
      }
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "Заявка с people больше вместимости любой комнаты отклонена с причиной too_big",
      "check": "test",
      "why_check": "отказ пишется как APP.REJECT с detail.reason; для заявки, превышающей max seats, должен быть отказ too_big и не должно быть бронирования",
      "expect": [
        {"match": {"event": "APP.REJECT", "detail.reason": "too_big"}, "min": 1},
        {"none": {"event": "APP.BOOK"}},
        {"none": {"event": "APP.REJECT", "detail.reason": {"in": ["bad_time", "no_room"]}}}
      ],
      "counterexample": {
        "text": "слишком большая заявка отклонена с неверной причиной no_room",
        "log": [
          {"event": "APP.REQUEST", "detail": {"id": "r1", "start": 9, "end": 11, "people": 10}},
          {"event": "APP.REJECT", "detail": {"id": "r1", "reason": "no_room"}}
        ]
      }
    }
  ],
  "REQ-0003": [
    {
      "id": "C4",
      "text": "В логе нет события APP.OVERLAP: две заявки в одной комнате не пересекаются (стык разрешён)",
      "check": "test",
      "why_check": "после каждого бронирования проверяется пересечение с уже занятыми интервалами той же комнаты; при обнаружении пишется APP.OVERLAP с id обеих заявок. Отсутствие таких событий означает, что пересечений не было",
      "expect": [
        {"none": {"event": "APP.OVERLAP"}}
      ],
      "counterexample": {
        "text": "в комнате small забронированы пересекающиеся интервалы 9-11 и 10-12",
        "log": [
          {"event": "APP.BOOK", "detail": {"id": "r1", "room": "small", "start": 9, "end": 11}},
          {"event": "APP.OVERLAP", "detail": {"id": "r2", "room": "small", "start": 10, "end": 12, "with": "r1"}},
          {"event": "APP.BOOK", "detail": {"id": "r2", "room": "small", "start": 10, "end": 12}}
        ]
      }
    },
    {
      "id": "C5",
      "text": "Стык не считается пересечением: пара заявок end==start бронируется в одну комнату без APP.OVERLAP",
      "check": "test",
      "why_check": "если вторая заявка начинается ровно в момент окончания первой и при этом бронируется, а APP.OVERLAP нет — правило 'встык можно' соблюдено",
      "expect": [
        {"match": {"event": "APP.BOOK", "detail.id": "r1"}, "min": 1},
        {"match": {"event": "APP.BOOK", "detail.id": "r2"}, "min": 1},
        {"none": {"event": "APP.OVERLAP"}}
      ],
      "counterexample": {
        "text": "стык ошибочно признан пересечением: вторая заявка отклонена с no_room",
        "log": [
          {"event": "APP.BOOK", "detail": {"id": "r1", "room": "small", "start": 9, "end": 11}},
          {"event": "APP.OVERLAP", "detail": {"id": "r2", "room": "small", "start": 11, "end": 12, "with": "r1"}},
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
      "why_check": "при выборе комнаты в лог пишется APP.PICK с detail.better_exists — флагом, существовала ли среди свободных подходящих комната с меньшим числом мест (или равная, но раньше в списке); для каждого бронирования флаг обязан быть false",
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
      "text": "Каждому бронированию предшествует APP.PICK с тем же id и комнатой",
      "check": "test",
      "why_check": "APP.PICK фиксирует результат выбора по правилу наименьшего числа мест; отсутствие PICK или несовпадение комнаты означало бы выбор вне правила",
      "expect": [
        {"match": {"event": "APP.PICK"}, "min": 1},
        {"none": {"event": "APP.BOOK", "detail.room": {"ne": "small"}}}
      ],
      "counterexample": {
        "text": "бронирование без события выбора: комната взята произвольно",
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
      "text": "Заявка, для которой подходящие комнаты есть, но все заняты, отклонена с причиной no_room",
      "check": "test",
      "why_check": "в лог пишется APP.CAPACITY с числом подходящих комнат (fit>0) и APP.REJECT с reason=no_room; бронирования быть не должно",
      "expect": [
        {"match": {"event": "APP.CAPACITY", "detail.fit": {"gte": 1}}, "min": 1},
        {"match": {"event": "APP.REJECT", "detail.reason": "no_room"}, "min": 1},
        {"none": {"event": "APP.BOOK"}},
        {"none": {"event": "APP.REJECT", "detail.reason": {"in": ["bad_time", "too_big"]}}}
      ],
      "counterexample": {
        "text": "при всех занятых комнатах заявка отклонена как too_big вместо no_room",
        "log": [
          {"event": "APP.CAPACITY", "detail": {"id": "r1", "fit": 1}},
          {"event": "APP.REJECT", "detail": {"id": "r1", "reason": "too_big"}}
        ]
      }
    },
    {
      "id": "C9",
      "text": "Если подходящих комнат нет вовсе (fit=0), причина не no_room",
      "check": "test",
      "why_check": "APP.CAPACITY с fit=0 отличает случай 'нет подходящих' от 'все заняты'; при fit=0 отказ с reason=no_room запрещён",
      "expect": [
        {"match": {"event": "APP.CAPACITY", "detail.fit": 0}, "min": 1},
        {"none": {"event": "APP.REJECT", "detail.reason": "no_room"}}
      ],
      "counterexample": {
        "text": "при отсутствии подходящих комнат выдана причина no_room",
        "log": [
          {"event": "APP.CAPACITY", "detail": {"id": "r1", "fit": 0}},
          {"event": "APP.REJECT", "detail": {"id": "r1", "reason": "no_room"}}
        ]
      }
    }
  ]
}
>>>
```

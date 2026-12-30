<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 757, "completion_tokens": 1858, "total_tokens": 2615, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 362}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00104255, "allowance": 0.00104255, "tokens": {"input": 757, "output": 1858, "reasoning": 362, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Заявка с end <= start отклоняется с причиной bad_time",
      "check": "test",
      "why_check": "Лог фиксирует событие отклонения с полем reason; для заявки с end<=start должно появиться ровно отклонение с reason=bad_time и не должно появиться подтверждение бронирования",
      "expect": [
        {"match": {"event": "APP.REQUEST.REJECTED", "detail.reason": "bad_time"}, "min": 1},
        {"none": {"event": "APP.REQUEST.BOOKED", "detail.reason": "bad_time"}}
      ]
    },
    {
      "id": "C2",
      "text": "Корректная заявка (end > start) не отклоняется с причиной bad_time",
      "check": "test",
      "why_check": "Если проверка времени работает по правилу end > start, то для валидной заявки событие APP.REQUEST.REJECTED с reason=bad_time не возникает",
      "expect": [
        {"none": {"event": "APP.REQUEST.REJECTED", "detail.reason": "bad_time", "detail.request_id": "ok-request"}}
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
        {"match": {"event": "APP.REQUEST.REJECTED", "detail.reason": "too_big"}, "min": 1}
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
      "text": "В одной комнате нет двух пересекающихся броней (стык разрешён)",
      "check": "test",
      "why_check": "При каждой попытке поставить бронь логируется APP.OVERLAP.CHECK с результатом; пересечение даёт событие APP.OVERLAP.DETECTED — таких событий быть не должно, а стык (end == start) не считается пересечением и не порождает DETECTED",
      "expect": [
        {"none": {"event": "APP.OVERLAP.DETECTED"}},
        {"match": {"event": "APP.OVERLAP.CHECK", "detail.overlap": false}, "min": 1}
      ]
    },
    {
      "id": "C6",
      "text": "Стык двух заявок (end == start) разрешён и обе бронируются в одну комнату",
      "check": "test",
      "why_check": "Обе заявки получают APP.REQUEST.BOOKED в одну и ту же комнату, при этом APP.OVERLAP.DETECTED отсутствует",
      "expect": [
        {"match": {"event": "APP.REQUEST.BOOKED"}, "min": 2},
        {"none": {"event": "APP.OVERLAP.DETECTED"}}
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C7",
      "text": "Из свободных подходящих комнат выбирается комната с наименьшим числом мест",
      "check": "test",
      "why_check": "Перед выбором логируются APP.ROOM.CANDIDATE для каждого подходящего свободного варианта (с seats), затем APP.ROOM.SELECTED; выбранные seats должны быть <= seats каждого кандидата, что фиксируется флагом better_exists=false",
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
      "why_check": "APP.ROOM.SELECTED содержит detail.room_index — индекс в исходном списке; при нескольких свободных комнатах с тем же числом мест выбранный индекс должен быть наименьшим, что фиксируется флагом earlier_tie_exists=false",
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
      "why_check": "Лог содержит APP.ROOM.CANDIDATE (подходящие есть) и APP.ROOM.ALL_BUSY, за которым следует APP.REQUEST.REJECTED с reason=no_room; APP.REQUEST.BOOKED для этой заявки отсутствует",
      "expect": [
        {"match": {"event": "APP.ROOM.ALL_BUSY"}, "min": 1},
        {"match": {"event": "APP.REQUEST.REJECTED", "detail.reason": "no_room"}, "min": 1},
        {"none": {"event": "APP.REQUEST.BOOKED", "detail.request_id": "busy-request"}}
      ]
    },
    {
      "id": "C10",
      "text": "Если подходящих комнат нет вовсе, событие ALL_BUSY не возникает (это другие причины отказа)",
      "check": "test",
      "why_check": "ALL_BUSY логируется только когда кандидаты были, но заняты; для заявки без подходящих комнат (too_big) событие ALL_BUSY отсутствует",
      "expect": [
        {"none": {"event": "APP.ROOM.ALL_BUSY", "detail.request_id": "too-big-request"}}
      ]
    }
  ]
}
>>>


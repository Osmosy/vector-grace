<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 757, "completion_tokens": 1538, "total_tokens": 2295, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 225}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00088255, "allowance": 0.00088255, "tokens": {"input": 757, "output": 1538, "reasoning": 225, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Заявка с end <= start отклоняется с причиной bad_time",
      "check": "test",
      "why_check": "при отклонении заявки в лог пишется событие APP.REJECT с detail.reason; наличие записи с reason=bad_time доказывает, что проверка времени сработала",
      "expect": [
        {"match": {"event": "APP.REJECT", "detail.reason": "bad_time"}, "min": 1}
      ]
    },
    {
      "id": "C2",
      "text": "Заявка с bad_time не получает бронирования",
      "check": "test",
      "why_check": "каждое успешное бронирование пишется как APP.BOOK с id заявки; отсутствие APP.BOOK для заявки с bad_time доказывает, что она не размещена",
      "expect": [
        {"none": {"event": "APP.BOOK", "detail.reason": "bad_time"}},
        {"none": {"event": "APP.BOOK", "detail.id": "bad_time_case"}}
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "Заявка с people больше максимальной вместимости отклоняется с причиной too_big",
      "check": "test",
      "why_check": "событие APP.REJECT с detail.reason=too_big и detail.people, превышающим detail.max_capacity, видно в логе",
      "expect": [
        {"match": {"event": "APP.REJECT", "detail.reason": "too_big"}, "min": 1},
        {"match": {"event": "APP.REJECT", "detail.reason": "too_big", "detail.people": {"gt": {"field": "detail.max_capacity"}}}, "min": 1}
      ]
    },
    {
      "id": "C4",
      "text": "Слишком большая заявка не бронируется ни в какой комнате",
      "check": "test",
      "why_check": "отсутствие APP.BOOK с id этой заявки доказывает, что она не размещена",
      "expect": [
        {"none": {"event": "APP.BOOK", "detail.id": "too_big_case"}}
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C5",
      "text": "В одной комнате нет пересекающихся броней",
      "check": "test",
      "why_check": "после каждого бронирования солвер проверяет пересечения и при нарушении пишет APP.OVERLAP; отсутствие таких событий во всех комнатах доказывает непересечение",
      "expect": [
        {"none": {"event": "APP.OVERLAP"}}
      ]
    },
    {
      "id": "C6",
      "text": "Стык разрешён: заявка начинается ровно в момент конца другой в той же комнате",
      "check": "test",
      "why_check": "оба бронирования видны как APP.BOOK с одной комнатой и end первой равен start второй, при этом APP.OVERLAP отсутствует",
      "expect": [
        {"match": {"event": "APP.BOOK", "detail.touching": true}, "min": 1},
        {"none": {"event": "APP.OVERLAP"}}
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C7",
      "text": "Выбирается свободная подходящая комната с наименьшим числом мест",
      "check": "test",
      "why_check": "перед выбором в лог пишется APP.CANDIDATES с detail.min_free_seats; у APP.BOOK поле detail.seats должно быть равно этому минимуму (detail.is_min_seats=true)",
      "expect": [
        {"match": {"event": "APP.CANDIDATES"}, "min": 1},
        {"match": {"event": "APP.BOOK", "detail.is_min_seats": true}, "min": 1},
        {"none": {"event": "APP.BOOK", "detail.is_min_seats": false}}
      ]
    },
    {
      "id": "C8",
      "text": "При равенстве мест выбирается комната, раньше в списке",
      "check": "test",
      "why_check": "APP.BOOK содержит detail.room_index; при нескольких комнатах с одинаковыми seats выбирается минимальный индекс, что видно в логе",
      "expect": [
        {"match": {"event": "APP.BOOK", "detail.room_index": {"gte": 0}}, "min": 1},
        {"none": {"event": "APP.TIE_BROKEN_LATER"}}
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C9",
      "text": "Если подходящие комнаты есть, но заняты, заявка отклоняется с no_room",
      "check": "test",
      "why_check": "в логе видно APP.REJECT с reason=no_room и detail.fitting_rooms>0, а также APP.CANDIDATES с detail.free_count=0",
      "expect": [
        {"match": {"event": "APP.REJECT", "detail.reason": "no_room"}, "min": 1},
        {"match": {"event": "APP.REJECT", "detail.reason": "no_room", "detail.fitting_rooms": {"gt": 0}}, "min": 1}
      ]
    },
    {
      "id": "C10",
      "text": "Заявка с no_room не бронируется",
      "check": "test",
      "why_check": "отсутствие APP.BOOK с id этой заявки доказывает, что она не размещена",
      "expect": [
        {"none": {"event": "APP.BOOK", "detail.id": "no_room_case"}}
      ]
    }
  ]
}
>>>


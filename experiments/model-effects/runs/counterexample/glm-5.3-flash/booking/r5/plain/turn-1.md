<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 757, "completion_tokens": 1460, "total_tokens": 2217, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 637}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00084355, "allowance": 0.00084355, "tokens": {"input": 757, "output": 1460, "reasoning": 637, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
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
      "text": "Заявка, не вмещающаяся ни в одну комнату, отклоняется с причиной too_big, и для неё не рассматривается ни один кандидат",
      "check": "test",
      "why_check": "Отклонение too_big видно в логе; отсутствие кандидатов с fits=true доказывает, что заявка не попала к распределению",
      "expect": [
        {"match": {"event": "APP.REQUEST_REJECTED", "detail.reason": "too_big"}, "min": 1},
        {"none": {"event": "APP.ROOM_CANDIDATE", "detail.fits": true}}
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C3",
      "text": "Ни одна пара заявок в одной комнате не пересекается по времени (стык разрешён)",
      "check": "test",
      "why_check": "Каждая проверка пересечения пишется в лог с булевым detail.overlap; условие none запрещает любые overlap=true, проверка стыка (end==start) даёт overlap=false",
      "expect": [
        {"match": {"event": "APP.OVERLAP_CHECK"}, "min": 1},
        {"none": {"event": "APP.OVERLAP_CHECK", "detail.overlap": true}}
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C4",
      "text": "Выбирается свободная подходящая комната с наименьшим числом мест; лучшей альтернативы не существует",
      "check": "test",
      "why_check": "Для каждого кандидата лог вычисляет detail.better_exists (есть ли свободный подходящий кандидат с меньшим seats или равным, но раньше в списке); none запрещает выбор, у которого была лучшая альтернатива, а APP.ROOM_PICKED подтверждает факт выбора",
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

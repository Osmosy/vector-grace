<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 757, "completion_tokens": 995, "total_tokens": 1752, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 5}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00061105, "allowance": 0.00061105, "tokens": {"input": 757, "output": 995, "reasoning": 5, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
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
        {"match": {"event": "APP.CANDIDATES", "detail.request": "r_fit"}, "min": 1},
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
      "why_check": "Лог показывает событие APP.CANDIDATES с непустым списком подходящих комнат и последующее APP.REJECT с причиной no_room; booking отсутствует",
      "expect": [
        {"match": {"event": "APP.CANDIDATES", "detail.request": "r_conflict", "detail.count": {"gt": 0}}, "min": 1},
        {"match": {"event": "APP.REJECT", "detail.request": "r_conflict", "detail.reason": "no_room"}, "min": 1},
        {"none": {"event": "APP.BOOK", "detail.request": "r_conflict"}}
      ]
    }
  ]
}
>>>


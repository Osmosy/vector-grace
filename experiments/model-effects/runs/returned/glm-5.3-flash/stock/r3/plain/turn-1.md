<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 789, "completion_tokens": 1794, "total_tokens": 2583, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 29}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00101535, "allowance": 0.00101535, "tokens": {"input": 789, "output": 1794, "reasoning": 29, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Операция 'in' увеличивает свободный остаток на qty, и это видно в логе",
      "check": "test",
      "why_check": "в логе фиксируются event APP.IN с detail.qty и detail.free_after — свободный остаток после операции; сравнение с prior free доказывает прирост",
      "expect": [
        {"match": {"event": "APP.IN", "detail.sku": "nut", "detail.qty": 2, "detail.free_after": 7}, "min": 1},
        {"match": {"event": "APP.IN", "detail.sku": "nut", "detail.free_before": 5}, "min": 1}
      ]
    },
    {
      "id": "C2",
      "text": "'in' для товара, которого раньше не было, создаёт его",
      "check": "test",
      "why_check": "в логе для нового товара free_before = 0 и запись о добавлении SKU в stock",
      "expect": [
        {"match": {"event": "APP.IN", "detail.sku": "newsku", "detail.free_before": 0, "detail.free_after": {"gt": 0}}, "min": 1},
        {"match": {"event": "APP.STOCK_ADDED", "detail.sku": "newsku"}, "min": 1}
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "'out' списывает только из свободного остатка, до нуля можно",
      "check": "test",
      "why_check": "в логе APP.OUT содержит detail.free_before, detail.free_after и detail.reserved_after; free_after >= 0, а reserved_after не меняется",
      "expect": [
        {"match": {"event": "APP.OUT", "detail.sku": "nut", "detail.free_after": 0}, "min": 1},
        {"none": {"event": "APP.OUT", "detail.free_after": {"lt": 0}}},
        {"none": {"event": "APP.OUT", "detail.reserved_delta": {"gt": 0}}}
      ]
    },
    {
      "id": "C4",
      "text": "'out' не проходит, если свободного остатка не хватает или товара нет",
      "check": "test",
      "why_check": "неудачная операция даёт APP.REJECT с detail.op='out' и detail.reason, и не даёт APP.OUT; номер попадает в failed",
      "expect": [
        {"match": {"event": "APP.REJECT", "detail.op": "out", "detail.reason": "insufficient_free"}, "min": 1},
        {"match": {"event": "APP.REJECT", "detail.op": "out", "detail.reason": "unknown_sku"}, "min": 1},
        {"none": {"event": "APP.OUT", "detail.index": {"in": [2, 4]}}}
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C5",
      "text": "'reserve' переносит qty из свободного остатка в резерв",
      "check": "test",
      "why_check": "в логе APP.RESERVE видно detail.free_before, detail.free_after, detail.reserved_after; free уменьшился ровно на qty, резерв вырос на qty",
      "expect": [
        {"match": {"event": "APP.RESERVE", "detail.id": "r1", "detail.sku": "nut", "detail.qty": 3, "detail.free_before": 6, "detail.free_after": 3, "detail.reserved_after": 3}, "min": 1},
        {"none": {"event": "APP.RESERVE", "detail.free_after": {"lt": 0}}}
      ]
    },
    {
      "id": "C6",
      "text": "'reserve' не проходит при нехватке, отсутствии товара или действующем id",
      "check": "test",
      "why_check": "APP.REJECT с detail.op='reserve' и соответствующими reason; повторный reserve с тем же id отклоняется с reason='duplicate_id'",
      "expect": [
        {"match": {"event": "APP.REJECT", "detail.op": "reserve", "detail.reason": "insufficient_free"}, "min": 1},
        {"match": {"event": "APP.REJECT", "detail.op": "reserve", "detail.reason": "unknown_sku"}, "min": 1},
        {"match": {"event": "APP.REJECT", "detail.op": "reserve", "detail.reason": "duplicate_id", "detail.id": "r1"}, "min": 1},
        {"none": {"event": "APP.RESERVE", "detail.reason": {"exists": true}}}
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C7",
      "text": "'cancel' возвращает резерв в свободный остаток",
      "check": "test",
      "why_check": "в логе APP.CANCEL видно detail.reserved_before, detail.reserved_after=0 и detail.free_after = free_before + qty",
      "expect": [
        {"match": {"event": "APP.CANCEL", "detail.id": "r1", "detail.sku": "nut", "detail.reserved_after": 0, "detail.free_after": 6}, "min": 1},
        {"match": {"event": "APP.CANCEL", "detail.reserved_before": {"gt": 0}}, "min": 1}
      ]
    },
    {
      "id": "C8",
      "text": "'cancel' не проходит, если действующего резерва с таким id нет",
      "check": "test",
      "why_check": "APP.REJECT с detail.op='cancel', detail.reason='unknown_id'; APP.CANCEL для этого id отсутствует",
      "expect": [
        {"match": {"event": "APP.REJECT", "detail.op": "cancel", "detail.reason": "unknown_id"}, "min": 1},
        {"none": {"event": "APP.CANCEL", "detail.id": "nope"}}
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C9",
      "text": "Номер каждой непрошедшей операции есть в failed, номера прошедших — нет",
      "check": "test",
      "why_check": "каждая запись лога несёт detail.index; APP.REJECT имеет detail.index, APP.IN/OUT/RESERVE/CANCEL — тоже; наборы индексов не пересекаются и покрывают все операции",
      "expect": [
        {"match": {"event": "APP.REJECT", "detail.index": {"gte": 0}}, "min": 1},
        {"match": {"event": "APP.OP_DONE", "detail.index": {"gte": 0}}, "min": 1},
        {"none": {"event": "APP.OP_DONE", "detail.index": {"in": [3, 5, 6]}}},
        {"none": {"event": "APP.REJECT", "detail.index": {"in": [0, 1, 2, 4]}}}
      ]
    },
    {
      "id": "C10",
      "text": "Итоговый failed отсортирован по возрастанию и содержит ровно индексы отклонённых операций",
      "check": "test",
      "why_check": "в конце лога запись APP.RESULT с detail.failed; количество APP.REJECT совпадает с длиной failed",
      "expect": [
        {"match": {"event": "APP.RESULT", "detail.failed": [3, 5, 6]}, "min": 1},
        {"match": {"event": "APP.RESULT", "detail.stock.nut.reserved": 0, "detail.stock.nut.free": 6}, "min": 1}
      ]
    }
  ]
}
>>>


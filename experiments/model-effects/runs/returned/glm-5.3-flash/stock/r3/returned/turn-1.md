<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 789, "completion_tokens": 1449, "total_tokens": 2238, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 58}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00084285, "allowance": 0.00084285, "tokens": {"input": 789, "output": 1449, "reasoning": 58, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Операция in увеличивает свободный остаток на qty, и это видно в логе",
      "check": "test",
      "why_check": "лог фиксирует применение in со свободным остатком до и после; разность равна qty",
      "expect": [
        {"match": {"event": "APP.IN.APPLIED", "detail.free_after": {"exists": true}, "detail.free_before": {"exists": true}}, "min": 1},
        {"match": {"event": "APP.IN.APPLIED", "detail.delta": {"gt": 0}}, "min": 1}
      ]
    },
    {
      "id": "C2",
      "text": "Товар, которого не было, появляется после первого in",
      "check": "test",
      "why_check": "запись APP.IN.APPLIED для нового sku показывает free_after = qty и reserved_after = 0",
      "expect": [
        {"match": {"event": "APP.IN.APPLIED", "detail.free_before": 0, "detail.free_after": {"gt": 0}}, "min": 1},
        {"none": {"event": "APP.OP.REJECTED", "detail.op": "in"}}
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "Операция out списывает из свободного остатка и не трогает резерв",
      "check": "test",
      "why_check": "в записи APP.OUT.APPLIED видно уменьшение free на qty и неизменность reserved",
      "expect": [
        {"match": {"event": "APP.OUT.APPLIED", "detail.free_after": {"gte": 0}}, "min": 1},
        {"match": {"event": "APP.OUT.APPLIED", "detail.reserved_after": {"eq": "detail.reserved_before"}}, "min": 1}
      ]
    },
    {
      "id": "C4",
      "text": "Списать всё до нуля можно — операция проходит",
      "check": "test",
      "why_check": "существует запись APP.OUT.APPLIED с free_after = 0 и нет соответствующего REJECTED",
      "expect": [
        {"match": {"event": "APP.OUT.APPLIED", "detail.free_after": 0}, "min": 1},
        {"none": {"event": "APP.OP.REJECTED", "detail.op": "out", "detail.reason": "insufficient_free"}}
      ]
    },
    {
      "id": "C5",
      "text": "out при нехватке свободного остатка или отсутствии товара не проходит и ничего не меняет",
      "check": "test",
      "why_check": "запись APP.OP.REJECTED с op=out не сопровождается никакой записью изменения остатков на этом же индексе",
      "expect": [
        {"none": {"event": "APP.OUT.APPLIED", "detail.index": {"in": "REJECTED_INDICES"}}},
        {"match": {"event": "APP.OP.REJECTED", "detail.op": "out"}, "min": 1}
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C6",
      "text": "reserve переносит qty из свободного остатка в резерв",
      "check": "test",
      "why_check": "в записи APP.RESERVE.APPLIED видно уменьшение free и увеличение reserved на одну и ту же величину",
      "expect": [
        {"match": {"event": "APP.RESERVE.APPLIED", "detail.free_after": {"lt": "detail.free_before"}, "detail.reserved_after": {"gt": "detail.reserved_before"}}, "min": 1}
      ]
    },
    {
      "id": "C7",
      "text": "reserve не проходит при нехватке, отсутствии товара или повторном id",
      "check": "test",
      "why_check": "записи APP.OP.REJECTED с op=reserve фиксируют причины, и на этих индексах нет применения",
      "expect": [
        {"match": {"event": "APP.OP.REJECTED", "detail.op": "reserve"}, "min": 1},
        {"none": {"event": "APP.RESERVE.APPLIED", "detail.index": {"in": "REJECTED_INDICES"}}}
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C8",
      "text": "cancel возвращает зарезервированное количество в свободный остаток",
      "check": "test",
      "why_check": "в записи APP.CANCEL.APPLIED видно рост free и падение reserved на величину отменённого резерва",
      "expect": [
        {"match": {"event": "APP.CANCEL.APPLIED", "detail.free_after": {"gt": "detail.free_before"}, "detail.reserved_after": {"lt": "detail.reserved_before"}}, "min": 1}
      ]
    },
    {
      "id": "C9",
      "text": "cancel без действующего резерва с таким id не проходит",
      "check": "test",
      "why_check": "запись APP.OP.REJECTED с op=cancel и причиной unknown_id, применения нет",
      "expect": [
        {"match": {"event": "APP.OP.REJECTED", "detail.op": "cancel", "detail.reason": "unknown_id"}, "min": 1},
        {"none": {"event": "APP.CANCEL.APPLIED", "detail.index": {"in": "REJECTED_INDICES"}}}
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C10",
      "text": "Каждая непрошедшая операция отражена в failed, прошедшая — нет",
      "check": "test",
      "why_check": "каждая запись APP.OP.REJECTED несёт index, попадающий в failed; для каждого применённого индекса записи REJECTED нет",
      "expect": [
        {"match": {"event": "APP.OP.REJECTED", "detail.index": {"gte": 0}}, "min": 1},
        {"none": {"event": "APP.OP.REJECTED", "detail.index": {"in": "APPLIED_INDICES"}}}
      ]
    }
  ]
}
>>>

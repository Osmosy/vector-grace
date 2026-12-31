<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 789, "completion_tokens": 1057, "total_tokens": 1846, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 24}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00064685, "allowance": 0.00064685, "tokens": {"input": 789, "output": 1057, "reasoning": 24, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Операция in увеличивает свободный остаток на qty",
      "check": "test",
      "why_check": "в логе видна запись APP.IN с дельтой free, равной qty",
      "expect": [
        {"match": {"event": "APP.IN", "detail.free_delta": {"eq": 2}}, "min": 1}
      ]
    },
    {
      "id": "C2",
      "text": "in для товара, которого раньше не было, создаёт его",
      "check": "test",
      "why_check": "запись APP.IN с признаком created=true",
      "expect": [
        {"match": {"event": "APP.IN", "detail.created": true}, "min": 1}
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "out списывает из свободного остатка, до нуля включительно",
      "check": "test",
      "why_check": "запись APP.OUT с дельтой free, равной -qty",
      "expect": [
        {"match": {"event": "APP.OUT", "detail.free_delta": {"lt": 0}}, "min": 1}
      ]
    },
    {
      "id": "C4",
      "text": "out при нехватке или отсутствии товара не проходит и ничего не меняет",
      "check": "test",
      "why_check": "запись APP.REJECT с op=out; отсутствие APP.OUT после неё в том же номере",
      "expect": [
        {"match": {"event": "APP.REJECT", "detail.op": "out"}, "min": 1},
        {"none": {"event": "APP.OUT", "detail.op_index": {"in": [4, 5]}}}
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C5",
      "text": "reserve переносит qty из free в reserved",
      "check": "test",
      "why_check": "запись APP.RESERVE с дельтами free=-qty и reserved=+qty",
      "expect": [
        {"match": {"event": "APP.RESERVE", "detail.free_delta": {"lt": 0}, "detail.reserved_delta": {"gt": 0}}, "min": 1}
      ]
    },
    {
      "id": "C6",
      "text": "reserve при нехватке, отсутствии товара или занятом id не проходит",
      "check": "test",
      "why_check": "запись APP.REJECT с op=reserve",
      "expect": [
        {"match": {"event": "APP.REJECT", "detail.op": "reserve"}, "min": 1}
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C7",
      "text": "cancel возвращает резерв в свободный остаток",
      "check": "test",
      "why_check": "запись APP.CANCEL с дельтами free=+qty и reserved=-qty",
      "expect": [
        {"match": {"event": "APP.CANCEL", "detail.free_delta": {"gt": 0}, "detail.reserved_delta": {"lt": 0}}, "min": 1}
      ]
    },
    {
      "id": "C8",
      "text": "cancel без действующего резерва с таким id не проходит",
      "check": "test",
      "why_check": "запись APP.REJECT с op=cancel и причиной unknown_id",
      "expect": [
        {"match": {"event": "APP.REJECT", "detail.op": "cancel", "detail.reason": "unknown_id"}, "min": 1}
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C9",
      "text": "номер каждой непрошедшей операции попадает в failed, прошедшей — нет",
      "check": "test",
      "why_check": "каждой APP.REJECT соответствует detail.op_index, и итоговый failed их содержит; APP.OK несёт op_index прошедших",
      "expect": [
        {"match": {"event": "APP.REJECT", "detail.op_index": {"exists": true}}, "min": 1},
        {"match": {"event": "APP.FAILED", "detail.op_index": {"gte": 0}}, "min": 1},
        {"none": {"event": "APP.OK", "detail.op_index": {"in": [4, 5]}}}
      ]
    }
  ]
}
>>>


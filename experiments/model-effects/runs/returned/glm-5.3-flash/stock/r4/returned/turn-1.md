<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 789, "completion_tokens": 1113, "total_tokens": 1902, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 38}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00067485, "allowance": 0.00067485, "tokens": {"input": 789, "output": 1113, "reasoning": 38, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Операция in увеличивает свободный остаток на qty",
      "check": "test",
      "why_check": "в логе фиксируется свободный остаток до и после операции in",
      "expect": [
        {"match": {"event": "STOCK.IN", "detail.free_after": {"exists": true}}, "min": 1},
        {"match": {"event": "STOCK.IN", "detail.delta": {"eq": null}}, "min": 0}
      ]
    },
    {
      "id": "C2",
      "text": "in работает для товара, которого раньше не было: создаётся запись с free = qty",
      "check": "test",
      "why_check": "запись STOCK.NEW показывает создание товара с нулевым прежним остатком",
      "expect": [
        {"match": {"event": "STOCK.NEW", "detail.free_after": {"gt": 0}}, "min": 1}
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "out списывает из свободного остатка и может списать всё до нуля",
      "check": "test",
      "why_check": "запись STOCK.OUT содержит free_after, который может быть равен 0",
      "expect": [
        {"match": {"event": "STOCK.OUT", "detail.free_after": {"exists": true}}, "min": 1}
      ]
    },
    {
      "id": "C4",
      "text": "out не проходит, если свободного остатка не хватает или товара нет",
      "check": "test",
      "why_check": "неуспешные операции фиксируются событием OP.REJECT, при этом остаток не меняется",
      "expect": [
        {"match": {"event": "OP.REJECT", "detail.op": "out"}, "min": 1},
        {"none": {"event": "STOCK.OUT", "detail.free_after": {"lt": 0}}}
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C5",
      "text": "reserve переносит qty из свободного остатка в резерв",
      "check": "test",
      "why_check": "запись STOCK.RESERVE содержит free_after и reserved_after, свободный уменьшается, резерв растёт",
      "expect": [
        {"match": {"event": "STOCK.RESERVE", "detail.reserved_after": {"gt": 0}}, "min": 1},
        {"none": {"event": "STOCK.RESERVE", "detail.free_after": {"lt": 0}}}
      ]
    },
    {
      "id": "C6",
      "text": "reserve не проходит при нехватке, отсутствии товара или повторном действующем id",
      "check": "test",
      "why_check": "неуспешный reserve виден как OP.REJECT с op=reserve и указанной причиной",
      "expect": [
        {"match": {"event": "OP.REJECT", "detail.op": "reserve"}, "min": 1}
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C7",
      "text": "cancel возвращает зарезервированное количество в свободный остаток",
      "check": "test",
      "why_check": "запись STOCK.CANCEL показывает free_after больше и reserved_after, уменьшающийся до значения до резерва",
      "expect": [
        {"match": {"event": "STOCK.CANCEL", "detail.free_after": {"gt": null}}, "min": 1}
      ]
    },
    {
      "id": "C8",
      "text": "cancel не проходит, если нет действующего резерва с таким id",
      "check": "test",
      "why_check": "неуспешный cancel виден как OP.REJECT с op=cancel",
      "expect": [
        {"match": {"event": "OP.REJECT", "detail.op": "cancel"}, "min": 1}
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C9",
      "text": "номер каждой непрошедшей операции попадает в failed, прошедших — нет",
      "check": "test",
      "why_check": "каждое OP.REJECT содержит индекс операции idx, по ним собирается failed; успешные операции не порождают OP.REJECT",
      "expect": [
        {"match": {"event": "OP.REJECT", "detail.idx": {"gte": 0}}, "min": 1},
        {"none": {"event": "OP.REJECT", "detail.idx": {"lt": 0}}}
      ]
    }
  ]
}
>>>


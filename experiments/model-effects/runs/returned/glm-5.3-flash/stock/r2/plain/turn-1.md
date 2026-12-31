<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 789, "completion_tokens": 1557, "total_tokens": 2346, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 49}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00089685, "allowance": 0.00089685, "tokens": {"input": 789, "output": 1557, "reasoning": 49, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Операция in увеличивает свободный остаток на qty",
      "check": "test",
      "why_check": "В логе после APP.IN видны свободный остаток до и после; разность равна qty",
      "expect": [
        {"match": {"event": "APP.IN", "detail.after_free": {"gte": 1}}, "min": 1},
        {"match": {"event": "APP.IN", "detail.delta": {"gt": 0}}, "min": 1}
      ]
    },
    {
      "id": "C2",
      "text": "in создаёт товар, которого раньше не было",
      "check": "test",
      "why_check": "В логе есть APP.IN с before_free=0 и before_exists=false, после — товар существует",
      "expect": [
        {"match": {"event": "APP.IN", "detail.before_exists": false}, "min": 1},
        {"match": {"event": "APP.IN", "detail.before_exists": false, "detail.after_exists": true}, "min": 1}
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "out списывает из свободного остатка и не трогает резерв",
      "check": "test",
      "why_check": "В APP.OUT видны free до/после и reserved до/после; free падает на qty, reserved не меняется",
      "expect": [
        {"match": {"event": "APP.OUT", "detail.delta": {"lt": 0}}, "min": 1},
        {"match": {"event": "APP.OUT", "detail.reserved_delta": 0}, "min": 1}
      ]
    },
    {
      "id": "C4",
      "text": "out может списать всё до нуля",
      "check": "test",
      "why_check": "Есть прошедший APP.OUT с after_free=0 и событие APP.ACCEPTED для этой операции",
      "expect": [
        {"match": {"event": "APP.OUT", "detail.after_free": 0}, "min": 1}
      ]
    },
    {
      "id": "C5",
      "text": "out не проходит, если не хватает свободного остатка или товара нет",
      "check": "test",
      "why_check": "Неудачные операции видны как APP.REJECT с reason и попадают в failed, при этом остатки не меняются (after == before)",
      "expect": [
        {"match": {"event": "APP.REJECT", "detail.op": "out", "detail.reason": "insufficient"}, "min": 1},
        {"match": {"event": "APP.REJECT", "detail.op": "out", "detail.reason": "no_sku"}, "min": 1},
        {"match": {"event": "APP.REJECT", "detail.op": "out", "detail.after_free": {"eq": "before_free"}}, "min": 1}
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C6",
      "text": "reserve переносит qty из свободного остатка в резерв",
      "check": "test",
      "why_check": "В APP.RESERVE видны free до/после и reserved до/после: free падает на qty, reserved растёт на qty",
      "expect": [
        {"match": {"event": "APP.RESERVE", "detail.free_delta": {"lt": 0}}, "min": 1},
        {"match": {"event": "APP.RESERVE", "detail.reserved_delta": {"gt": 0}}, "min": 1}
      ]
    },
    {
      "id": "C7",
      "text": "reserve не проходит при нехватке, отсутствии товара или дублирующемся id",
      "check": "test",
      "why_check": "APP.REJECT с op=reserve и reasonами insufficient/no_sku/duplicate_id, при этом резервы и остатки не меняются",
      "expect": [
        {"match": {"event": "APP.REJECT", "detail.op": "reserve", "detail.reason": {"in": ["insufficient", "no_sku", "duplicate_id"]}}, "min": 1},
        {"match": {"event": "APP.REJECT", "detail.op": "reserve", "detail.free_delta": 0, "detail.reserved_delta": 0}, "min": 1}
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C8",
      "text": "cancel возвращает резерв в свободный остаток",
      "check": "test",
      "why_check": "В APP.CANCEL видны free до/после и reserved до/после: free растёт на qty, reserved падает на qty",
      "expect": [
        {"match": {"event": "APP.CANCEL", "detail.free_delta": {"gt": 0}}, "min": 1},
        {"match": {"event": "APP.CANCEL", "detail.reserved_delta": {"lt": 0}}, "min": 1}
      ]
    },
    {
      "id": "C9",
      "text": "cancel не проходит, если нет действующего резерва с таким id",
      "check": "test",
      "why_check": "APP.REJECT с op=cancel и reason=no_reservation; повторный cancel того же id отклоняется",
      "expect": [
        {"match": {"event": "APP.REJECT", "detail.op": "cancel", "detail.reason": "no_reservation"}, "min": 1},
        {"match": {"event": "APP.REJECT", "detail.op": "cancel", "detail.free_delta": 0, "detail.reserved_delta": 0}, "min": 1}
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C10",
      "text": "Каждая непрошедшая операция попадает в failed с её номером, прошедшие — нет",
      "check": "test",
      "why_check": "Каждая операция логируется с индексом; APP.REJECT несёт detail.index, APP.ACCEPTED — свой; итоговый APP.FAILED_LIST совпадает с набором индексов REJECT",
      "expect": [
        {"match": {"event": "APP.REJECT", "detail.index": {"exists": true}}, "min": 1},
        {"match": {"event": "APP.FAILED_LIST", "detail.failed": {"exists": true}}, "min": 1},
        {"none": {"event": "APP.ACCEPTED", "detail.index": {"in": "APP.REJECT.detail.index"}}}
      ]
    }
  ]
}
>>>


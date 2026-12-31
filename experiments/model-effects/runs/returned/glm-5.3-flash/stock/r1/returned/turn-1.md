<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 789, "completion_tokens": 1832, "total_tokens": 2621, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 77}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00103435, "allowance": 0.00103435, "tokens": {"input": 789, "output": 1832, "reasoning": 77, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Операция 'in' увеличивает свободный остаток товара",
      "check": "test",
      "why_check": "в логе видно событие прихода с sku, qty и новым значением free; свободный остаток после 'in' больше, чем до операции",
      "expect": [
        {"match": {"event": "APP.STOCK.IN", "detail.sku": "nut", "detail.qty": 2}, "min": 1},
        {"match": {"event": "APP.STOCK.IN", "detail.free_after": 7}, "min": 1}
      ]
    },
    {
      "id": "C2",
      "text": "Товар, которого не было вначале, появляется в stock после 'in'",
      "check": "test",
      "why_check": "событие APP.STOCK.IN для нового sku содержит факт создания записи товара с free = qty",
      "expect": [
        {"match": {"event": "APP.STOCK.IN", "detail.created": true, "detail.free_after": {"eq": "detail.qty"}}, "min": 1}
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "Операция 'out' списывает из свободного остатка, не трогая резерв",
      "check": "test",
      "why_check": "событие списания содержит free_after; резерв при этом не меняется",
      "expect": [
        {"match": {"event": "APP.STOCK.OUT", "detail.sku": "nut", "detail.free_after": 5}, "min": 1},
        {"none": {"event": "APP.STOCK.OUT", "detail.reserved_after": {"gt": 0}}}
      ]
    },
    {
      "id": "C4",
      "text": "'out' больше свободного остатка не проходит и ничего не меняет",
      "check": "test",
      "why_check": "в логе есть событие отказа с причиной 'insufficient' и его индекс попадает в failed",
      "expect": [
        {"match": {"event": "APP.OP.FAILED", "detail.op": "out", "detail.reason": "insufficient"}, "min": 1},
        {"none": {"event": "APP.STOCK.OUT", "detail.free_after": {"lt": 0}}}
      ]
    },
    {
      "id": "C5",
      "text": "'out' отсутствующего товара не проходит",
      "check": "test",
      "why_check": "в логе есть отказ с причиной 'no_sku' для 'out'",
      "expect": [
        {"match": {"event": "APP.OP.FAILED", "detail.op": "out", "detail.reason": "no_sku"}, "min": 1}
      ]
    },
    {
      "id": "C6",
      "text": "Списать всё до нуля можно: 'out' равный free проходит",
      "check": "test",
      "why_check": "событие успешного списания с free_after = 0 присутствует в логе",
      "expect": [
        {"match": {"event": "APP.STOCK.OUT", "detail.free_after": 0}, "min": 1}
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C7",
      "text": "'reserve' переносит qty из free в reserved",
      "check": "test",
      "why_check": "событие создания резерва содержит free_after и reserved_after; free уменьшился на qty, reserved вырос на qty",
      "expect": [
        {"match": {"event": "APP.RESERVE.CREATED", "detail.id": "r1", "detail.qty": 3, "detail.free_after": 3, "detail.reserved_after": 3}, "min": 1}
      ]
    },
    {
      "id": "C8",
      "text": "'reserve' при нехватке свободного остатка не проходит",
      "check": "test",
      "why_check": "в логе есть отказ reserve с причиной 'insufficient'",
      "expect": [
        {"match": {"event": "APP.OP.FAILED", "detail.op": "reserve", "detail.reason": "insufficient"}, "min": 1}
      ]
    },
    {
      "id": "C9",
      "text": "'reserve' отсутствующего товара не проходит",
      "check": "test",
      "why_check": "в логе есть отказ reserve с причиной 'no_sku'",
      "expect": [
        {"match": {"event": "APP.OP.FAILED", "detail.op": "reserve", "detail.reason": "no_sku"}, "min": 1}
      ]
    },
    {
      "id": "C10",
      "text": "Повторный 'reserve' с действующим id не проходит",
      "check": "test",
      "why_check": "в логе есть отказ reserve с причиной 'duplicate_id' и только одно событие создания резерва с этим id",
      "expect": [
        {"match": {"event": "APP.OP.FAILED", "detail.op": "reserve", "detail.reason": "duplicate_id"}, "min": 1},
        {"match": {"event": "APP.RESERVE.CREATED", "detail.id": "r1"}, "min": 1},
        {"none": {"event": "APP.RESERVE.CREATED", "detail.id": "r1", "detail.seq": {"gt": 1}}}
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C11",
      "text": "'cancel' возвращает зарезервированное количество в свободный остаток",
      "check": "test",
      "why_check": "событие отмены резерва содержит free_after и reserved_after; после cancel резерва с этим id больше нет",
      "expect": [
        {"match": {"event": "APP.RESERVE.CANCELLED", "detail.id": "r1", "detail.free_after": 6, "detail.reserved_after": 0}, "min": 1}
      ]
    },
    {
      "id": "C12",
      "text": "'cancel' без действующего резерва с таким id не проходит",
      "check": "test",
      "why_check": "в логе есть отказ cancel с причиной 'no_reserve' (нет резерва или уже отменён)",
      "expect": [
        {"match": {"event": "APP.OP.FAILED", "detail.op": "cancel", "detail.reason": "no_reserve"}, "min": 1}
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C13",
      "text": "Каждая непрошедшая операция даёт запись в failed, прошедшая — нет",
      "check": "test",
      "why_check": "каждый отказ логируется событием APP.OP.FAILED с индексом операции; успешные операции логируются событиями применения без отказа; множество индексов отказов равно множеству индексов в failed",
      "expect": [
        {"match": {"event": "APP.OP.FAILED", "detail.index": 0}, "min": 1},
        {"match": {"event": "APP.OP.FAILED", "detail.index": 1}, "min": 1},
        {"match": {"event": "APP.OP.FAILED", "detail.index": 2}, "min": 1},
        {"match": {"event": "APP.OP.FAILED", "detail.index": 3}, "min": 1},
        {"none": {"event": "APP.OP.FAILED", "detail.index": 4}},
        {"none": {"event": "APP.OP.APPLIED", "detail.failed": true}}
      ]
    }
  ]
}
>>>

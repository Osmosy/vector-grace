<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 789, "completion_tokens": 2405, "total_tokens": 3194, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 61}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00132085, "allowance": 0.00132085, "tokens": {"input": 789, "output": 2405, "reasoning": 61, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Операция 'in' увеличивает свободный остаток на qty",
      "check": "test",
      "why_check": "в логе видны события APP.IN.OK со свободным остатком до и после; разница равна qty",
      "expect": [
        {"match": {"event": "APP.IN.OK", "detail.qty": {"gt": 0}}, "min": 1},
        {"match": {"event": "APP.IN.OK", "detail.free_before": {"exists": 1}, "detail.free_after": {"exists": 1}}, "min": 1},
        {"none": {"event": "APP.IN.APPLIED", "detail.free_after": {"lt": 0}}}
      ]
    },
    {
      "id": "C2",
      "text": "Товар, которого не было, появляется после 'in'",
      "check": "test",
      "why_check": "событие APP.IN.OK для нового sku содержит free_after, равный qty; в итоговом состоянии APP.STOCK.FINAL этот sku присутствует",
      "expect": [
        {"match": {"event": "APP.IN.OK", "detail.new_sku": true}, "min": 1},
        {"match": {"event": "APP.STOCK.FINAL", "detail.sku": {"in": ["новый"]}, "detail.free": {"gt": 0}}, "min": 1}
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "'out' списывает из свободного остатка, не трогая резерв",
      "check": "test",
      "why_check": "событие APP.OUT.OK показывает free_before > free_after на qty и reserved_before == reserved_after",
      "expect": [
        {"match": {"event": "APP.OUT.OK", "detail.qty": {"gt": 0}}, "min": 1},
        {"match": {"event": "APP.OUT.OK", "detail.reserved_before": {"eq": 0}, "detail.reserved_after": {"eq": 0}}, "min": 1}
      ]
    },
    {
      "id": "C4",
      "text": "Списать всё до нуля можно",
      "check": "test",
      "why_check": "существует APP.OUT.OK, после которого free_after == 0, и этот индекс отсутствует в failed",
      "expect": [
        {"match": {"event": "APP.OUT.OK", "detail.free_after": 0}, "min": 1},
        {"none": {"event": "APP.OP.FAILED", "detail.index": {"in": ["индекс обнуляющего out"]}}}
      ]
    },
    {
      "id": "C5",
      "text": "'out' не проходит, если свободного остатка не хватает",
      "check": "test",
      "why_check": "появляется APP.OP.FAILED с reason=NO_FREE, состояние не меняется (free_after == free_before), индекс попадает в failed",
      "expect": [
        {"match": {"event": "APP.OP.FAILED", "detail.op": "out", "detail.reason": "NO_FREE"}, "min": 1},
        {"match": {"event": "APP.OP.FAILED", "detail.op": "out", "detail.reason": "NO_FREE", "detail.free_after": {"eq": 0}}, "min": 1},
        {"none": {"event": "APP.OUT.OK", "detail.free_after": {"lt": 0}}}
      ]
    },
    {
      "id": "C6",
      "text": "'out' не проходит, если товара нет вообще",
      "check": "test",
      "why_check": "появляется APP.OP.FAILED с reason=NO_SKU и sku, которого нет в APP.STOCK.FINAL",
      "expect": [
        {"match": {"event": "APP.OP.FAILED", "detail.op": "out", "detail.reason": "NO_SKU"}, "min": 1},
        {"none": {"event": "APP.STOCK.FINAL", "detail.sku": {"in": ["несуществующий"]}}}
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C7",
      "text": "'reserve' переносит qty из свободного остатка в резерв",
      "check": "test",
      "why_check": "событие APP.RESERVE.OK показывает free_after == free_before - qty и reserved_after == reserved_before + qty",
      "expect": [
        {"match": {"event": "APP.RESERVE.OK", "detail.qty": {"gt": 0}}, "min": 1},
        {"match": {"event": "APP.RESERVE.OK", "detail.free_after": {"lt": 0}}, "min": 0},
        {"none": {"event": "APP.RESERVE.OK", "detail.free_after": {"lt": 0}}}
      ]
    },
    {
      "id": "C8",
      "text": "'reserve' не проходит при нехватке свободного остатка",
      "check": "test",
      "why_check": "появляется APP.OP.FAILED с op=reserve, reason=NO_FREE, и свободный остаток не уменьшился",
      "expect": [
        {"match": {"event": "APP.OP.FAILED", "detail.op": "reserve", "detail.reason": "NO_FREE"}, "min": 1},
        {"match": {"event": "APP.OP.FAILED", "detail.op": "reserve", "detail.reason": "NO_FREE", "detail.free_after": {"eq": 0}}, "min": 1}
      ]
    },
    {
      "id": "C9",
      "text": "'reserve' не проходит с уже действующим id",
      "check": "test",
      "why_check": "появляется APP.OP.FAILED с reason=DUP_ID, и первый резерв с этим id остаётся действующим (виден в APP.RESERVE.ACTIVE)",
      "expect": [
        {"match": {"event": "APP.OP.FAILED", "detail.op": "reserve", "detail.reason": "DUP_ID"}, "min": 1},
        {"match": {"event": "APP.RESERVE.ACTIVE", "detail.id": {"in": ["повторный id"]}, "detail.count": 1}, "min": 1}
      ]
    },
    {
      "id": "C10",
      "text": "'reserve' не проходит, если товара нет",
      "check": "test",
      "why_check": "появляется APP.OP.FAILED с op=reserve, reason=NO_SKU",
      "expect": [
        {"match": {"event": "APP.OP.FAILED", "detail.op": "reserve", "detail.reason": "NO_SKU"}, "min": 1},
        {"none": {"event": "APP.RESERVE.OK", "detail.sku": {"in": ["несуществующий"]}}}
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C11",
      "text": "'cancel' возвращает зарезервированное количество в свободный остаток",
      "check": "test",
      "why_check": "событие APP.CANCEL.OK показывает free_after == free_before + qty и reserved_after == reserved_before - qty",
      "expect": [
        {"match": {"event": "APP.CANCEL.OK", "detail.qty": {"gt": 0}}, "min": 1},
        {"match": {"event": "APP.CANCEL.OK", "detail.reserved_after": 0}, "min": 1}
      ]
    },
    {
      "id": "C12",
      "text": "'cancel' не проходит, если действующего резерва с таким id нет",
      "check": "test",
      "why_check": "появляется APP.OP.FAILED с op=cancel, reason=NO_RESERVE, и остатки не меняются",
      "expect": [
        {"match": {"event": "APP.OP.FAILED", "detail.op": "cancel", "detail.reason": "NO_RESERVE"}, "min": 1},
        {"match": {"event": "APP.OP.FAILED", "detail.op": "cancel", "detail.reason": "NO_RESERVE", "detail.free_after": {"eq": 0}}, "min": 1},
        {"none": {"event": "APP.CANCEL.OK", "detail.id": {"in": ["неизвестный id"]}}}
      ]
    },
    {
      "id": "C13",
      "text": "После успешного cancel тот же id можно использовать заново",
      "check": "test",
      "why_check": "после APP.CANCEL.OK для id следует успешный APP.RESERVE.OK с тем же id",
      "expect": [
        {"match": {"event": "APP.CANCEL.OK"}, "min": 1},
        {"match": {"event": "APP.RESERVE.OK", "detail.reused_id": true}, "min": 1}
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C14",
      "text": "Каждая непрошедшая операция попадает в failed, прошедшая — нет",
      "check": "test",
      "why_check": "каждое APP.OP.FAILED содержит уникальный detail.index; финальное событие APP.FAILED.LIST содержит ровно эти индексы по возрастанию",
      "expect": [
        {"match": {"event": "APP.OP.FAILED", "detail.index": {"gte": 0}}, "min": 1},
        {"match": {"event": "APP.FAILED.LIST", "detail.indices": {"exists": 1}, "detail.sorted": true}, "min": 1},
        {"none": {"event": "APP.FAILED.LIST", "detail.indices": {"in": ["индексы успешных операций"]}}}
      ]
    },
    {
      "id": "C15",
      "text": "Непрошедшая операция не меняет остатки",
      "check": "test",
      "why_check": "для каждого APP.OP.FAILED free_after == free_before и reserved_after == reserved_before",
      "expect": [
        {"match": {"event": "APP.OP.FAILED", "detail.free_after": {"eq": 0}}, "min": 1},
        {"none": {"event": "APP.OP.FAILED", "detail.free_after": {"ne": 0}}}
      ]
    }
  ]
}
>>>


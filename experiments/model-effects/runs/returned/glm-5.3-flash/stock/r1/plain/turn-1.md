<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 789, "completion_tokens": 1507, "total_tokens": 2296, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00087185, "allowance": 0.00087185, "tokens": {"input": 789, "output": 1507, "reasoning": 0, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Операция in увеличивает свободный остаток товара на qty",
      "check": "test",
      "why_check": "в логе видны события прихода и состояние свободного остатка после операции",
      "expect": [
        {"match": {"event": "APP.IN.APPLIED", "detail.sku": "nut", "detail.qty": 2}, "min": 1},
        {"match": {"event": "APP.STOCK.STATE", "detail.sku": "nut", "detail.free": 7, "detail.reserved": 0}, "min": 1}
      ]
    },
    {
      "id": "C2",
      "text": "in для товара, которого не было, создаёт его с free = qty",
      "check": "test",
      "why_check": "событие прихода по новому sku и состояние с free, равным qty",
      "expect": [
        {"match": {"event": "APP.IN.APPLIED", "detail.sku": {"in": ["new1", "bolt"]}, "detail.qty": {"gt": 0}}, "min": 1},
        {"match": {"event": "APP.STOCK.STATE", "detail.sku": {"in": ["new1", "bolt"]}, "detail.free": {"gt": 0}}, "min": 1}
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "out списывает из свободного остатка, резерв не трогает",
      "check": "test",
      "why_check": "после успешного out видно уменьшение free при неизменном reserved",
      "expect": [
        {"match": {"event": "APP.OUT.APPLIED", "detail.sku": "nut", "detail.qty": 1}, "min": 1},
        {"match": {"event": "APP.STOCK.STATE", "detail.sku": "nut", "detail.free": 6, "detail.reserved": 0}, "min": 1}
      ]
    },
    {
      "id": "C4",
      "text": "out, когда свободного остатка не хватает или товара нет, не проходит и номер попадает в failed",
      "check": "test",
      "why_check": "видно событие отказа out без последующего изменения остатка",
      "expect": [
        {"match": {"event": "APP.OUT.REJECTED", "detail.reason": {"in": ["no_sku", "not_enough_free"]}}, "min": 1},
        {"match": {"event": "APP.FAILED", "detail.op_index": {"gte": 0}}, "min": 1}
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C5",
      "text": "reserve переносит qty из free в reserved",
      "check": "test",
      "why_check": "после успешного reserve free уменьшается на qty, reserved увеличивается на qty",
      "expect": [
        {"match": {"event": "APP.RESERVE.APPLIED", "detail.id": "r1", "detail.sku": "nut", "detail.qty": 3}, "min": 1},
        {"match": {"event": "APP.STOCK.STATE", "detail.sku": "nut", "detail.free": 3, "detail.reserved": 3}, "min": 1}
      ]
    },
    {
      "id": "C6",
      "text": "reserve не проходит при нехватке свободного остатка, отсутствии товара или повторном действующем id",
      "check": "test",
      "why_check": "видно событие отказа reserve с одной из этих причин и запись в failed",
      "expect": [
        {"match": {"event": "APP.RESERVE.REJECTED", "detail.reason": {"in": ["no_sku", "not_enough_free", "duplicate_id"]}}, "min": 1},
        {"none": {"event": "APP.RESERVE.APPLIED", "detail.id": {"eq": "dup"}}}
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C7",
      "text": "cancel возвращает зарезервированное количество в свободный остаток",
      "check": "test",
      "why_check": "после успешного cancel free увеличивается на qty резерва, reserved уменьшается до 0",
      "expect": [
        {"match": {"event": "APP.CANCEL.APPLIED", "detail.id": "r1", "detail.qty": 3}, "min": 1},
        {"match": {"event": "APP.STOCK.STATE", "detail.sku": "nut", "detail.free": 6, "detail.reserved": 0}, "min": 1}
      ]
    },
    {
      "id": "C8",
      "text": "cancel несуществующего или уже отменённого id не проходит",
      "check": "test",
      "why_check": "видно событие отказа cancel и запись в failed",
      "expect": [
        {"match": {"event": "APP.CANCEL.REJECTED", "detail.reason": "no_such_reserve"}, "min": 1},
        {"none": {"event": "APP.CANCEL.APPLIED", "detail.id": {"eq": "ghost"}}}
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C9",
      "text": "каждая непрошедшая операция попадает в failed ровно один раз, прошедшие — нет",
      "check": "test",
      "why_check": "счётчики событий APP.FAILED и APP.OP.APPLIED позволяют проверить полноту и непересечение",
      "expect": [
        {"match": {"event": "APP.FAILED", "detail.op_index": {"gte": 0}}, "min": 1},
        {"none": {"event": "APP.FAILED", "detail.op_index": {"lt": 0}}},
        {"match": {"event": "APP.OP.APPLIED", "detail.op_index": {"gte": 0}}, "min": 1}
      ]
    },
    {
      "id": "C10",
      "text": "итоговый failed содержит номера всех непрошедших операций по возрастанию",
      "check": "test",
      "why_check": "финальное событие APP.RESULT.FAILED показывает итоговый список",
      "expect": [
        {"match": {"event": "APP.RESULT.FAILED", "detail.failed": {"exists": true}}, "min": 1},
        {"none": {"event": "APP.RESULT.FAILED", "detail.failed": {"eq": null}}}
      ]
    }
  ]
}
>>>

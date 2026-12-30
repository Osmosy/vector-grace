<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 780, "completion_tokens": 1445, "total_tokens": 2225, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 6}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0008395, "allowance": 0.0008395, "tokens": {"input": 780, "output": 1445, "reasoning": 6, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Повторный платёж с тем же id помечается как duplicate и не меняет остатки",
      "check": "test",
      "why_check": "Лог фиксирует событие повтора и остатки счетов до/после повтора; их равенство доказывает, что остатки не изменились",
      "expect": [
        {"match": {"event": "APP.PAYMENT.DUPLICATE", "detail.id": "p1"}, "min": 1},
        {"match": {"event": "APP.BALANCES.AFTER_DUPLICATE", "detail.balances": {"exists": true}}, "min": 1},
        {"none": {"event": "APP.BALANCE.CHANGED", "detail.due_to": "p1"}}
      ]
    },
    {
      "id": "C2",
      "text": "Повтор не меняет остатки, даже если первый платёж был отклонён",
      "check": "test",
      "why_check": "Сценарий: первый платёж отклонён, затем дубликат; лог показывает отклонение первого, статус duplicate второго и неизменные остатки",
      "expect": [
        {"match": {"event": "APP.PAYMENT.REJECTED", "detail.id": "p1"}, "min": 1},
        {"match": {"event": "APP.PAYMENT.DUPLICATE", "detail.id": "p1"}, "min": 1},
        {"match": {"event": "APP.BALANCES.AFTER_DUPLICATE", "detail.balances": {"exists": true}}, "min": 1},
        {"none": {"event": "APP.BALANCE.CHANGED", "detail.due_to": "p1"}}
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "Платёж с несуществующим счётом-источником отклоняется с причиной no_account и не меняет остатки",
      "check": "test",
      "why_check": "Лог содержит событие отклонения с detail.reason=no_account и не содержит изменения баланса из-за этого платежа",
      "expect": [
        {"match": {"event": "APP.PAYMENT.REJECTED", "detail.reason": "no_account", "detail.side": "from"}, "min": 1},
        {"none": {"event": "APP.BALANCE.CHANGED", "detail.due_to": {"in": ["p_missing_from", "p_missing_to"]}}}
      ]
    },
    {
      "id": "C4",
      "text": "Платёж на несуществующий счёт-получатель отклоняется с причиной no_account и не меняет остатки",
      "check": "test",
      "why_check": "Лог содержит событие отклонения с detail.reason=no_account для получателя и не содержит изменения баланса из-за этого платежа",
      "expect": [
        {"match": {"event": "APP.PAYMENT.REJECTED", "detail.reason": "no_account", "detail.side": "to"}, "min": 1},
        {"none": {"event": "APP.BALANCE.CHANGED", "detail.due_to": {"in": ["p_missing_from", "p_missing_to"]}}}
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C5",
      "text": "Платёж ровно на 1000 рублей проходит",
      "check": "test",
      "why_check": "Лог фиксирует успешное проведение платежа с detail.amount=1000",
      "expect": [
        {"match": {"event": "APP.PAYMENT.DONE", "detail.amount": 1000}, "min": 1}
      ]
    },
    {
      "id": "C6",
      "text": "Платёж больше 1000 рублей отклоняется с причиной limit и не меняет остатки",
      "check": "test",
      "why_check": "Лог содержит отклонение с detail.reason=limit и detail.amount>1000; изменение баланса из-за этого платежа отсутствует",
      "expect": [
        {"match": {"event": "APP.PAYMENT.REJECTED", "detail.reason": "limit", "detail.amount": {"gt": 1000}}, "min": 1},
        {"none": {"event": "APP.BALANCE.CHANGED", "detail.due_to": "p_over_limit"}}
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C7",
      "text": "Платёж, списывающий счёт ровно до нуля, проходит",
      "check": "test",
      "why_check": "Лог фиксирует успешное проведение платежа, после которого остаток источника равен 0",
      "expect": [
        {"match": {"event": "APP.PAYMENT.DONE", "detail.from_balance_after": 0}, "min": 1}
      ]
    },
    {
      "id": "C8",
      "text": "Платёж при нехватке средств отклоняется с причиной funds и не меняет остатки",
      "check": "test",
      "why_check": "Лог содержит отклонение с detail.reason=funds; изменение баланса из-за этого платежа отсутствует",
      "expect": [
        {"match": {"event": "APP.PAYMENT.REJECTED", "detail.reason": "funds"}, "min": 1},
        {"none": {"event": "APP.BALANCE.CHANGED", "detail.due_to": "p_no_funds"}}
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C9",
      "text": "Ни один отклонённый платёж не меняет остатки",
      "check": "test",
      "why_check": "Для каждого события APP.PAYMENT.REJECTED в логе нет соответствующего APP.BALANCE.CHANGED с тем же detail.id; также остатки после прогона совпадают с ожидаемыми",
      "expect": [
        {"match": {"event": "APP.PAYMENT.REJECTED"}, "min": 1},
        {"none": {"event": "APP.BALANCE.CHANGED", "detail.payment_status": "rejected"}},
        {"match": {"event": "APP.BALANCES.FINAL", "detail.balances": {"exists": true}}, "min": 1}
      ]
    }
  ]
}
>>>

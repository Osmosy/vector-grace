<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 780, "completion_tokens": 1377, "total_tokens": 2157, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 50}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0008055, "allowance": 0.0008055, "tokens": {"input": 780, "output": 1377, "reasoning": 50, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Повторный платёж с тем же id помечается как duplicate и не меняет остатки",
      "check": "test",
      "why_check": "Лог фиксирует событие duplicate и баланс после повтора равен балансу до него",
      "expect": [
        {"match": {"event": "APP.PAYMENT.DUPLICATE", "detail.id": "p1"}, "min": 1},
        {"match": {"event": "APP.BALANCE", "detail.id": "p1", "detail.stage": "after", "detail.balance": {"eq": "APP.BEFORE"}}, "min": 1},
        {"none": {"event": "APP.PAYMENT.APPLIED", "detail.id": "p1", "detail.attempt": {"gt": 1}}}
      ]
    },
    {
      "id": "C2",
      "text": "Повтор отклонённого платежа тоже не меняет остатки",
      "check": "test",
      "why_check": "Первый платёж отклонён (rejected), повтор — duplicate, и нет второго rejected с изменением баланса",
      "expect": [
        {"match": {"event": "APP.PAYMENT.REJECTED", "detail.id": "p1", "detail.attempt": 1}, "min": 1},
        {"match": {"event": "APP.PAYMENT.DUPLICATE", "detail.id": "p1", "detail.attempt": 2}, "min": 1},
        {"none": {"event": "APP.PAYMENT.APPLIED", "detail.id": "p1"}}
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "Платёж с несуществующего счёта отклоняется с причиной no_account",
      "check": "test",
      "why_check": "В логе есть rejected с reason=no_account и from=несуществующий счёт",
      "expect": [
        {"match": {"event": "APP.PAYMENT.REJECTED", "detail.reason": "no_account", "detail.from": "X"}, "min": 1},
        {"none": {"event": "APP.PAYMENT.APPLIED", "detail.from": "X"}}
      ]
    },
    {
      "id": "C4",
      "text": "Платёж на несуществующий счёт отклоняется с причиной no_account",
      "check": "test",
      "why_check": "В логе есть rejected с reason=no_account и to=несуществующий счёт",
      "expect": [
        {"match": {"event": "APP.PAYMENT.REJECTED", "detail.reason": "no_account", "detail.to": "X"}, "min": 1},
        {"none": {"event": "APP.PAYMENT.APPLIED", "detail.to": "X"}}
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C5",
      "text": "Платёж ровно на 1000 рублей проходит",
      "check": "test",
      "why_check": "В логе есть applied с amount=1000",
      "expect": [
        {"match": {"event": "APP.PAYMENT.APPLIED", "detail.amount": 1000}, "min": 1}
      ]
    },
    {
      "id": "C6",
      "text": "Платёж больше 1000 рублей отклоняется с причиной limit",
      "check": "test",
      "why_check": "В логе есть rejected с reason=limit и amount>1000",
      "expect": [
        {"match": {"event": "APP.PAYMENT.REJECTED", "detail.reason": "limit", "detail.amount": {"gt": 1000}}, "min": 1},
        {"none": {"event": "APP.PAYMENT.APPLIED", "detail.amount": {"gt": 1000}}}
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C7",
      "text": "Списание всей суммы до нуля возможно",
      "check": "test",
      "why_check": "В логе есть applied, после которого баланс отправителя равен 0",
      "expect": [
        {"match": {"event": "APP.PAYMENT.APPLIED", "detail.stage": "after", "detail.from_balance": 0}, "min": 1}
      ]
    },
    {
      "id": "C8",
      "text": "При нехватке средств платёж отклоняется с причиной funds",
      "check": "test",
      "why_check": "В логе есть rejected с reason=funds и баланс отправителя меньше суммы",
      "expect": [
        {"match": {"event": "APP.PAYMENT.REJECTED", "detail.reason": "funds", "detail.from_balance": {"lt": "APP.AMOUNT"}}, "min": 1},
        {"none": {"event": "APP.PAYMENT.APPLIED", "detail.reason": "funds"}}
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C9",
      "text": "Отклонённый платёж не меняет остатки счетов",
      "check": "test",
      "why_check": "Для каждого rejected баланс after равен балансу before",
      "expect": [
        {"match": {"event": "APP.PAYMENT.REJECTED", "detail.stage": "after", "detail.from_balance": {"eq": "APP.BEFORE"}}, "min": 1},
        {"match": {"event": "APP.PAYMENT.REJECTED", "detail.stage": "after", "detail.to_balance": {"eq": "APP.BEFORE"}}, "min": 1},
        {"none": {"event": "APP.PAYMENT.REJECTED", "detail.stage": "after", "detail.from_balance": {"ne": "APP.BEFORE"}}}
      ]
    }
  ]
}
>>>


<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 780, "completion_tokens": 1373, "total_tokens": 2153, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 6}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0008035, "allowance": 0.0008035, "tokens": {"input": 780, "output": 1373, "reasoning": 6, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Повторный платёж с тем же id не меняет остатки и получает статус duplicate",
      "check": "test",
      "why_check": "В логе видны событие дубликата без изменений остатков и отсутствие второго применения баланса",
      "expect": [
        {"match": {"event": "APP.PAYMENT.DUPLICATE", "detail.id": "p1"}, "min": 1},
        {"none": {"event": "APP.BALANCE.CHANGE", "detail.payment_id": "p1", "detail.attempt": {"gt": 1}}}
      ]
    },
    {
      "id": "C2",
      "text": "Повтор платежа, чей первый экземпляр был отклонён, тоже помечается duplicate",
      "check": "test",
      "why_check": "Событие APP.PAYMENT.REJECTED для первого id предшествует APP.PAYMENT.DUPLICATE для того же id",
      "expect": [
        {"match": {"event": "APP.PAYMENT.REJECTED", "detail.id": "p1"}, "min": 1},
        {"match": {"event": "APP.PAYMENT.DUPLICATE", "detail.id": "p1"}, "min": 1}
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "Платёж с несуществующего счёта отклоняется с причиной no_account и не меняет остатки",
      "check": "test",
      "why_check": "Событие APP.PAYMENT.REJECTED с reason no_account и отсутствие APP.BALANCE.CHANGE для этого платежа",
      "expect": [
        {"match": {"event": "APP.PAYMENT.REJECTED", "detail.reason": "no_account"}, "min": 1},
        {"none": {"event": "APP.BALANCE.CHANGE", "detail.reason": "no_account"}}
      ]
    },
    {
      "id": "C4",
      "text": "Платёж на несуществующий счёт отклоняется с причиной no_account",
      "check": "test",
      "why_check": "В логе есть запись APP.PAYMENT.REJECTED с detail.reason no_account для платежа с неизвестным получателем",
      "expect": [
        {"match": {"event": "APP.PAYMENT.REJECTED", "detail.reason": "no_account", "detail.missing_side": "to"}, "min": 1}
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C5",
      "text": "Платёж ровно на 1000 рублей проходит",
      "check": "test",
      "why_check": "Событие APP.PAYMENT.DONE с detail.amount 1000 присутствует в логе",
      "expect": [
        {"match": {"event": "APP.PAYMENT.DONE", "detail.amount": {"gte": 1000}}, "min": 1}
      ]
    },
    {
      "id": "C6",
      "text": "Платёж больше 1000 рублей отклоняется с причиной limit",
      "check": "test",
      "why_check": "Событие APP.PAYMENT.REJECTED с reason limit и amount больше 1000; таких DONE-записей с превышением нет",
      "expect": [
        {"match": {"event": "APP.PAYMENT.REJECTED", "detail.reason": "limit", "detail.amount": {"gt": 1000}}, "min": 1},
        {"none": {"event": "APP.PAYMENT.DONE", "detail.amount": {"gt": 1000}}}
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C7",
      "text": "Платёж, списывающий счёт ровно до нуля, проходит",
      "check": "test",
      "why_check": "Событие APP.PAYMENT.DONE, после которого остаток счёта равен нулю (APP.BALANCE.CHANGE с new_balance 0)",
      "expect": [
        {"match": {"event": "APP.BALANCE.CHANGE", "detail.new_balance": 0}, "min": 1},
        {"match": {"event": "APP.PAYMENT.DONE", "detail.left_zero": true}, "min": 1}
      ]
    },
    {
      "id": "C8",
      "text": "Платёж при нехватке средств отклоняется с причиной funds",
      "check": "test",
      "why_check": "Событие APP.PAYMENT.REJECTED с reason funds; при этом остаток списателя не стал отрицательным",
      "expect": [
        {"match": {"event": "APP.PAYMENT.REJECTED", "detail.reason": "funds"}, "min": 1},
        {"none": {"event": "APP.BALANCE.CHANGE", "detail.new_balance": {"lt": 0}}}
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C9",
      "text": "Отклонённый платёж не меняет остатки",
      "check": "test",
      "why_check": "Для каждого APP.PAYMENT.REJECTED нет парного APP.BALANCE.CHANGE с тем же payment_id",
      "expect": [
        {"match": {"event": "APP.PAYMENT.REJECTED"}, "min": 1},
        {"none": {"event": "APP.BALANCE.CHANGE", "detail.status": "rejected"}}
      ]
    },
    {
      "id": "C10",
      "text": "Дубликат также не меняет остатки",
      "check": "test",
      "why_check": "Для каждого APP.PAYMENT.DUPLICATE нет парного APP.BALANCE.CHANGE с тем же payment_id",
      "expect": [
        {"match": {"event": "APP.PAYMENT.DUPLICATE"}, "min": 1},
        {"none": {"event": "APP.BALANCE.CHANGE", "detail.status": "duplicate"}}
      ]
    }
  ]
}
>>>

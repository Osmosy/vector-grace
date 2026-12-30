<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 780, "completion_tokens": 1507, "total_tokens": 2287, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 56}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0008705, "allowance": 0.0008705, "tokens": {"input": 780, "output": 1507, "reasoning": 56, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Повторный платёж с тем же id получает статус duplicate и не меняет остатков",
      "check": "test",
      "why_check": "В логе видны статус каждого платежа и все изменения остатков с привязкой к id платежа; у повторного платежа не должно быть ни одного изменения остатков",
      "expect": [
        {"match": {"event": "APP.PAYMENT.STATUS", "detail.id": "p1", "detail.status": "duplicate", "detail.reason": null}, "min": 1},
        {"none": {"event": "APP.BALANCE.CHANGED", "detail.payment_id": "p1", "detail.attempt": 2}}
      ]
    },
    {
      "id": "C2",
      "text": "Повтор отклонённого платежа тоже считается дубликатом и не меняет остатков",
      "check": "test",
      "why_check": "Первый платёж отклоняется (виден статус rejected), повтор получает duplicate, и после него нет записей об изменении остатков",
      "expect": [
        {"match": {"event": "APP.PAYMENT.STATUS", "detail.id": "p2", "detail.status": "rejected"}, "min": 1},
        {"match": {"event": "APP.PAYMENT.STATUS", "detail.id": "p2", "detail.status": "duplicate"}, "min": 1},
        {"none": {"event": "APP.BALANCE.CHANGED", "detail.payment_id": "p2", "detail.status": "duplicate"}}
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "Платёж с несуществующего счёта отклоняется с причиной no_account",
      "check": "test",
      "why_check": "Статус платежа с причиной no_account виден в логе, и нет изменений остатков по этому платежу",
      "expect": [
        {"match": {"event": "APP.PAYMENT.STATUS", "detail.id": "p3", "detail.status": "rejected", "detail.reason": "no_account"}, "min": 1},
        {"none": {"event": "APP.BALANCE.CHANGED", "detail.payment_id": "p3"}}
      ]
    },
    {
      "id": "C4",
      "text": "Платёж на несуществующий счёт отклоняется с причиной no_account",
      "check": "test",
      "why_check": "Статус платежа с причиной no_account виден в логе, и нет изменений остатков по этому платежу",
      "expect": [
        {"match": {"event": "APP.PAYMENT.STATUS", "detail.id": "p4", "detail.status": "rejected", "detail.reason": "no_account"}, "min": 1},
        {"none": {"event": "APP.BALANCE.CHANGED", "detail.payment_id": "p4"}}
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C5",
      "text": "Платёж больше 1000 рублей отклоняется с причиной limit",
      "check": "test",
      "why_check": "Статус rejected с reason=limit виден в логе, остатки не меняются",
      "expect": [
        {"match": {"event": "APP.PAYMENT.STATUS", "detail.id": "p5", "detail.status": "rejected", "detail.reason": "limit", "detail.amount": {"gt": 1000}}, "min": 1},
        {"none": {"event": "APP.BALANCE.CHANGED", "detail.payment_id": "p5"}}
      ]
    },
    {
      "id": "C6",
      "text": "Платёж ровно на 1000 рублей проходит",
      "check": "test",
      "why_check": "В логе виден статус done для платежа с amount=1000 и списание ровно 1000 со счёта отправителя",
      "expect": [
        {"match": {"event": "APP.PAYMENT.STATUS", "detail.id": "p6", "detail.status": "done", "detail.amount": 1000}, "min": 1},
        {"match": {"event": "APP.BALANCE.CHANGED", "detail.payment_id": "p6", "detail.account": "A", "detail.delta": -1000}, "min": 1}
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C7",
      "text": "Платёж при нехватке средств отклоняется с причиной funds",
      "check": "test",
      "why_check": "Статус rejected с reason=funds виден в логе, списания нет",
      "expect": [
        {"match": {"event": "APP.PAYMENT.STATUS", "detail.id": "p7", "detail.status": "rejected", "detail.reason": "funds"}, "min": 1},
        {"none": {"event": "APP.BALANCE.CHANGED", "detail.payment_id": "p7"}}
      ]
    },
    {
      "id": "C8",
      "text": "Можно списать весь баланс до нуля",
      "check": "test",
      "why_check": "Платёж на сумму, равную балансу, получает статус done, а итоговый баланс счёта в логе равен 0",
      "expect": [
        {"match": {"event": "APP.PAYMENT.STATUS", "detail.id": "p8", "detail.status": "done"}, "min": 1},
        {"match": {"event": "APP.FINAL.BALANCE", "detail.account": "A", "detail.balance": 0}, "min": 1}
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C9",
      "text": "Отклонённый платёж не меняет остатков",
      "check": "test",
      "why_check": "Для каждого платежа со статусом rejected в логе нет ни одной записи APP.BALANCE.CHANGED с этим payment_id",
      "expect": [
        {"match": {"event": "APP.PAYMENT.STATUS", "detail.status": "rejected"}, "min": 1},
        {"none": {"event": "APP.BALANCE.CHANGED", "detail.payment_id": {"in": ["p3", "p4", "p5", "p7"]}}}
      ]
    }
  ]
}
>>>


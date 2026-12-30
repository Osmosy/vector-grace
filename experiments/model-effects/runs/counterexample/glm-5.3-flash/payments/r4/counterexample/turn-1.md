<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 926, "completion_tokens": 2576, "total_tokens": 3502, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 324}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0014269, "allowance": 0.0014269, "tokens": {"input": 926, "output": 2576, "reasoning": 324, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Повторный платёж с тем же id помечается как duplicate и не меняет остатки, даже если первый платёж был отклонён",
      "check": "test",
      "why_check": "лог содержит событие APP.PAYMENT.DUPLICATE для повторного id, а события APP.BALANCE.CHANGE несут payment_id — по нему видно, что списаний/зачислений для дубликата нет",
      "expect": [
        {"match": {"event": "APP.PAYMENT.DUPLICATE", "detail.id": "p1"}, "min": 1},
        {"none": {"event": "APP.BALANCE.CHANGE", "detail.payment_id": "p1", "detail.attempt": 2}}
      ],
      "counterexample": {
        "text": "дубликат отклонённого платежа снова списал деньги",
        "log": [
          {"event": "APP.PAYMENT.REJECTED", "detail": {"id": "p1", "attempt": 1, "reason": "funds"}},
          {"event": "APP.PAYMENT.DUPLICATE", "detail": {"id": "p1", "attempt": 2}},
          {"event": "APP.BALANCE.CHANGE", "detail": {"payment_id": "p1", "attempt": 2, "account": "A", "delta": -10.5}},
          {"event": "APP.BALANCE.CHANGE", "detail": {"payment_id": "p1", "attempt": 2, "account": "B", "delta": 10.5}}
        ]
      }
    }
  ],
  "REQ-0002": [
    {
      "id": "C2",
      "text": "Платёж с несуществующим счётом-отправителем или получателем отклоняется с причиной no_account",
      "check": "test",
      "why_check": "в логе есть APP.PAYMENT.REJECTED с detail.reason = no_account для платежа с неизвестным счётом",
      "expect": [
        {"match": {"event": "APP.PAYMENT.REJECTED", "detail.id": "pX", "detail.reason": "no_account"}, "min": 1}
      ],
      "counterexample": {
        "text": "платёж на несуществующий счёт прошёл и начислил деньги неизвестному счёту",
        "log": [
          {"event": "APP.PAYMENT.ACCEPTED", "detail": {"id": "pX", "from": "A", "to": "GHOST", "amount": 10.0}},
          {"event": "APP.BALANCE.CHANGE", "detail": {"payment_id": "pX", "account": "A", "delta": -10.0}},
          {"event": "APP.BALANCE.CHANGE", "detail": {"payment_id": "pX", "account": "GHOST", "delta": 10.0}}
        ]
      }
    },
    {
      "id": "C3",
      "text": "Платёж с неизвестным счётом не был применён (нет ACCEPTED для него)",
      "check": "test",
      "why_check": "отсутствие APP.PAYMENT.ACCEPTED для этого id показывает, что платёж не прошёл",
      "expect": [
        {"none": {"event": "APP.PAYMENT.ACCEPTED", "detail.id": "pX"}}
      ],
      "counterexample": {
        "text": "платёж с неизвестным счётом получил статус done",
        "log": [
          {"event": "APP.PAYMENT.REJECTED", "detail": {"id": "pOTHER", "reason": "funds"}},
          {"event": "APP.PAYMENT.ACCEPTED", "detail": {"id": "pX", "from": "A", "to": "GHOST", "amount": 10.0}}
        ]
      }
    }
  ],
  "REQ-0003": [
    {
      "id": "C4",
      "text": "Платёж больше 1000 рублей отклоняется с причиной limit",
      "check": "test",
      "why_check": "в логе есть APP.PAYMENT.REJECTED с detail.reason = limit для платежа на 1500 рублей",
      "expect": [
        {"match": {"event": "APP.PAYMENT.REJECTED", "detail.id": "pBIG", "detail.reason": "limit", "detail.amount": 1500.0}, "min": 1}
      ],
      "counterexample": {
        "text": "платёж на 1500 рублей прошёл как обычный",
        "log": [
          {"event": "APP.PAYMENT.ACCEPTED", "detail": {"id": "pOK", "amount": 100.0}},
          {"event": "APP.PAYMENT.ACCEPTED", "detail": {"id": "pBIG", "amount": 1500.0}},
          {"event": "APP.BALANCE.CHANGE", "detail": {"payment_id": "pBIG", "account": "A", "delta": -1500.0}}
        ]
      }
    },
    {
      "id": "C5",
      "text": "Ни один применённый платёж не превышает 1000 рублей, при этом ровно 1000 разрешено",
      "check": "test",
      "why_check": "среди событий APP.PAYMENT.ACCEPTED нет сумм больше 1000, а платёж ровно на 1000 присутствует со статусом done",
      "expect": [
        {"none": {"event": "APP.PAYMENT.ACCEPTED", "detail.amount": {"gt": 1000}}},
        {"match": {"event": "APP.PAYMENT.ACCEPTED", "detail.amount": 1000}, "min": 1}
      ],
      "counterexample": {
        "text": "проверка пропускает платежи на 1000.01, считая их допустимыми",
        "log": [
          {"event": "APP.PAYMENT.ACCEPTED", "detail": {"id": "pMAX", "amount": 1000}},
          {"event": "APP.PAYMENT.ACCEPTED", "detail": {"id": "pOVER", "amount": 1000.01}}
        ]
      }
    }
  ],
  "REQ-0004": [
    {
      "id": "C6",
      "text": "Платёж при нехватке средств отклоняется с причиной funds",
      "check": "test",
      "why_check": "в логе есть APP.PAYMENT.REJECTED с detail.reason = funds для платежа, превышающего баланс",
      "expect": [
        {"match": {"event": "APP.PAYMENT.REJECTED", "detail.id": "pPOOR", "detail.reason": "funds"}, "min": 1}
      ],
      "counterexample": {
        "text": "платёж больше баланса прошёл и увёл счёт в минус",
        "log": [
          {"event": "APP.PAYMENT.ACCEPTED", "detail": {"id": "pPOOR", "amount": 500.0}},
          {"event": "APP.BALANCE.CHANGE", "detail": {"payment_id": "pPOOR", "account": "B", "delta": -500.0, "balance_after": -400.0}}
        ]
      }
    },
    {
      "id": "C7",
      "text": "Списание всего до нуля разрешено: платёж ровно по остатку применяется",
      "check": "test",
      "why_check": "платёж, равный остатку счёта, получает APP.PAYMENT.ACCEPTED, а соответствующий APP.BALANCE.CHANCE выводит баланс ровно в 0",
      "expect": [
        {"match": {"event": "APP.PAYMENT.ACCEPTED", "detail.id": "pEXACT"}, "min": 1},
        {"match": {"event": "APP.BALANCE.CHANGE", "detail.payment_id": "pEXACT", "detail.balance_after": 0}, "min": 1}
      ],
      "counterexample": {
        "text": "списание до нуля запрещено — корректный платёж по остатку отклонён",
        "log": [
          {"event": "APP.PAYMENT.REJECTED", "detail": {"id": "pEXACT", "reason": "funds"}},
          {"event": "APP.BALANCE.CHANGE", "detail": {"payment_id": "pOTHER", "account": "A", "delta": -10.0, "balance_after": 90.0}}
        ]
      }
    }
  ],
  "REQ-0005": [
    {
      "id": "C8",
      "text": "Отклонённый платёж не меняет остатки: нет APP.BALANCE.CHANGE с его payment_id",
      "check": "test",
      "why_check": "каждое изменение баланса привязано к payment_id; для отклонённого id таких событий нет",
      "expect": [
        {"match": {"event": "APP.PAYMENT.REJECTED", "detail.id": "pBAD", "detail.reason": "funds"}, "min": 1},
        {"none": {"event": "APP.BALANCE.CHANGE", "detail.payment_id": "pBAD"}}
      ],
      "counterexample": {
        "text": "отклонённый платёж всё же списал деньги",
        "log": [
          {"event": "APP.PAYMENT.REJECTED", "detail": {"id": "pBAD", "reason": "funds"}},
          {"event": "APP.PAYMENT.ACCEPTED", "detail": {"id": "pGOOD", "amount": 5.0}},
          {"event": "APP.BALANCE.CHANGE", "detail": {"payment_id": "pGOOD", "account": "A", "delta": -5.0}},
          {"event": "APP.BALANCE.CHANGE", "detail": {"payment_id": "pBAD", "account": "A", "delta": -999.0}}
        ]
      }
    }
  ]
}
>>>


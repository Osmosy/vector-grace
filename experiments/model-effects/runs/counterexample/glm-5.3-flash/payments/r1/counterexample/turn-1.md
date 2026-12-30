<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 926, "completion_tokens": 2845, "total_tokens": 3771, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 435}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0015614, "allowance": 0.0015614, "tokens": {"input": 926, "output": 2845, "reasoning": 435, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Повторный платёж с уже встречавшимся id помечается как duplicate и не меняет остатки",
      "check": "test",
      "why_check": "Повтор платежа p2 виден в логе как APP.PAYMENT.DUPLICATE, а списаний/зачислений с payment_id=p2 нет — значит остатки не изменились",
      "expect": [
        {"match": {"event": "APP.PAYMENT.DUPLICATE", "detail.payment_id": "p2"}, "min": 1},
        {"none": {"event": "APP.BALANCE.CHANGE", "detail.payment_id": "p2"}},
        {"none": {"event": "APP.PAYMENT.REJECTED", "detail.payment_id": "p2"}}
      ],
      "counterexample": {
        "text": "Повторный платёж p2 применён второй раз: появились изменения остатков",
        "log": [
          {"event": "APP.PAYMENT.DUPLICATE", "detail": {"payment_id": "p2"}},
          {"event": "APP.BALANCE.CHANGE", "detail": {"payment_id": "p2", "account": "A", "delta": -10.5}},
          {"event": "APP.BALANCE.CHANGE", "detail": {"payment_id": "p2", "account": "B", "delta": 10.5}}
        ]
      }
    },
    {
      "id": "C2",
      "text": "Duplicate-статус ставится даже если первая попытка была отклонена",
      "check": "test",
      "why_check": "Первый платёж p3 отклонён (REJECTED), повтор p3 всё равно DUPLICATE, а не REJECTED и не ACCEPTED",
      "expect": [
        {"match": {"event": "APP.PAYMENT.REJECTED", "detail.payment_id": "p3"}, "min": 1},
        {"match": {"event": "APP.PAYMENT.DUPLICATE", "detail.payment_id": "p3"}, "min": 1},
        {"none": {"event": "APP.PAYMENT.ACCEPTED", "detail.payment_id": "p3"}}
      ],
      "counterexample": {
        "text": "Повтор отклонённого платежа снова отклонён вместо duplicate",
        "log": [
          {"event": "APP.PAYMENT.REJECTED", "detail": {"payment_id": "p3", "reason": "funds"}},
          {"event": "APP.PAYMENT.REJECTED", "detail": {"payment_id": "p3", "reason": "funds"}}
        ]
      }
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "Платёж с несуществующим счётом отклоняется с причиной no_account",
      "check": "test",
      "why_check": "В логе есть APP.PAYMENT.REJECTED с reason=no_account для платежа p4, и этот платёж не был принят",
      "expect": [
        {"match": {"event": "APP.PAYMENT.REJECTED", "detail.payment_id": "p4", "detail.reason": "no_account"}, "min": 1},
        {"none": {"event": "APP.PAYMENT.ACCEPTED", "detail.payment_id": "p4"}}
      ],
      "counterexample": {
        "text": "Платёж с неизвестным счётом принят вместо отклонения",
        "log": [
          {"event": "APP.PAYMENT.ACCEPTED", "detail": {"payment_id": "p4", "amount": 10.5}},
          {"event": "APP.BALANCE.CHANGE", "detail": {"payment_id": "p4", "account": "X", "delta": -10.5}}
        ]
      }
    },
    {
      "id": "C4",
      "text": "Платёж на несуществующий счёт тоже отклоняется с no_account",
      "check": "test",
      "why_check": "Платёж p5 (получатель Y отсутствует) отклонён с reason=no_account",
      "expect": [
        {"match": {"event": "APP.PAYMENT.REJECTED", "detail.payment_id": "p5", "detail.reason": "no_account"}, "min": 1},
        {"none": {"event": "APP.BALANCE.CHANGE", "detail.payment_id": "p5"}}
      ],
      "counterexample": {
        "text": "Платёж на неизвестный счёт отклонён с другой причиной (funds), хотя счёта нет",
        "log": [
          {"event": "APP.PAYMENT.REJECTED", "detail": {"payment_id": "p5", "reason": "funds"}}
        ]
      }
    }
  ],
  "REQ-0003": [
    {
      "id": "C5",
      "text": "Платёж больше 1000 рублей отклоняется с причиной limit",
      "check": "test",
      "why_check": "Платёж p6 на 1500 рублей отклонён с reason=limit и не принят",
      "expect": [
        {"match": {"event": "APP.PAYMENT.REJECTED", "detail.payment_id": "p6", "detail.reason": "limit", "detail.amount": {"gt": 1000}}, "min": 1},
        {"none": {"event": "APP.PAYMENT.ACCEPTED", "detail.payment_id": "p6"}}
      ],
      "counterexample": {
        "text": "Платёж 1500 рублей принят — лимит не проверяется",
        "log": [
          {"event": "APP.PAYMENT.ACCEPTED", "detail": {"payment_id": "p6", "amount": 1500}},
          {"event": "APP.BALANCE.CHANGE", "detail": {"payment_id": "p6", "account": "A", "delta": -1500}}
        ]
      }
    },
    {
      "id": "C6",
      "text": "Платёж ровно на 1000 рублей разрешён",
      "check": "test",
      "why_check": "Платёж p7 на 1000 рублей принят (APP.PAYMENT.ACCEPTED), отклонения с reason=limit для него нет",
      "expect": [
        {"match": {"event": "APP.PAYMENT.ACCEPTED", "detail.payment_id": "p7", "detail.amount": 1000}, "min": 1},
        {"none": {"event": "APP.PAYMENT.REJECTED", "detail.payment_id": "p7", "detail.reason": "limit"}}
      ],
      "counterexample": {
        "text": "Граница включена неверно: платёж ровно 1000 рублей отклонён по limit",
        "log": [
          {"event": "APP.PAYMENT.REJECTED", "detail": {"payment_id": "p7", "reason": "limit", "amount": 1000}}
        ]
      }
    }
  ],
  "REQ-0004": [
    {
      "id": "C7",
      "text": "Платёж при нехватке средств отклоняется с причиной funds",
      "check": "test",
      "why_check": "Платёж p8 на сумму больше остатка счёта A отклонён с reason=funds и не принят",
      "expect": [
        {"match": {"event": "APP.PAYMENT.REJECTED", "detail.payment_id": "p8", "detail.reason": "funds"}, "min": 1},
        {"none": {"event": "APP.PAYMENT.ACCEPTED", "detail.payment_id": "p8"}}
      ],
      "counterexample": {
        "text": "Платёж больше остатка принят, остаток стал отрицательным",
        "log": [
          {"event": "APP.PAYMENT.ACCEPTED", "detail": {"payment_id": "p8", "amount": 500}},
          {"event": "APP.BALANCE.CHANGE", "detail": {"payment_id": "p8", "account": "B", "delta": -500}},
          {"event": "APP.BALANCE.SNAPSHOT", "detail": {"account": "B", "balance": -450.5}}
        ]
      }
    },
    {
      "id": "C8",
      "text": "Списание всего остатка до нуля разрешено",
      "check": "test",
      "why_check": "Платёж p9 на весь остаток счёта A принят, а снапшот показывает баланс A ровно 0",
      "expect": [
        {"match": {"event": "APP.PAYMENT.ACCEPTED", "detail.payment_id": "p9"}, "min": 1},
        {"match": {"event": "APP.BALANCE.SNAPSHOT", "detail.account": "A", "detail.balance": 0}, "min": 1},
        {"none": {"event": "APP.PAYMENT.REJECTED", "detail.payment_id": "p9", "detail.reason": "funds"}}
      ],
      "counterexample": {
        "text": "Списание до нуля запрещено: платёж на весь остаток отклонён по funds",
        "log": [
          {"event": "APP.PAYMENT.REJECTED", "detail": {"payment_id": "p9", "reason": "funds", "amount": 100}}
        ]
      }
    }
  ],
  "REQ-0005": [
    {
      "id": "C9",
      "text": "Ни один отклонённый платёж не меняет остатки",
      "check": "test",
      "why_check": "Для каждого отклонённого платежа (p4, p5, p6, p8) в логе нет ни одного APP.BALANCE.CHANGE с его payment_id",
      "expect": [
        {"match": {"event": "APP.PAYMENT.REJECTED", "detail.reason": {"in": ["no_account", "limit", "funds"]}}, "min": 1},
        {"none": {"event": "APP.BALANCE.CHANGE", "detail.payment_id": {"in": ["p4", "p5", "p6", "p8"]}}}
      ],
      "counterexample": {
        "text": "Отклонённый по funds платёж p8 всё же списал деньги со счёта",
        "log": [
          {"event": "APP.PAYMENT.REJECTED", "detail": {"payment_id": "p8", "reason": "funds"}},
          {"event": "APP.BALANCE.CHANGE", "detail": {"payment_id": "p8", "account": "A", "delta": -500}},
          {"event": "APP.BALANCE.SNAPSHOT", "detail": {"account": "A", "balance": -400.5}}
        ]
      }
    }
  ]
}
>>>

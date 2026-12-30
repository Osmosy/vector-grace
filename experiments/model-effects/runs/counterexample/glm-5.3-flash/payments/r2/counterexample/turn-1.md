<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 926, "completion_tokens": 3198, "total_tokens": 4124, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 737}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0017379, "allowance": 0.0017379, "tokens": {"input": 926, "output": 3198, "reasoning": 737, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Повторный платёж с тем же id помечается как duplicate и не применяется второй раз",
      "check": "test",
      "why_check": "В логе видно каждое применение платежа с номером попытки; для повторного id есть запись DUPLICATE и нет второй записи APPLIED с attempt=2",
      "expect": [
        {"match": {"event": "APP.PAYMENT.DUPLICATE", "detail.id": "p1"}, "min": 1},
        {"none": {"event": "APP.PAYMENT.APPLIED", "detail.id": "p1", "detail.attempt": 2}}
      ],
      "counterexample": {
        "text": "Платёж с повторным id применён второй раз: остатки изменились дважды",
        "log": [
          {"event": "APP.PAYMENT.APPLIED", "detail": {"id": "p1", "attempt": 1, "amount": 10.5}},
          {"event": "APP.PAYMENT.APPLIED", "detail": {"id": "p1", "attempt": 2, "amount": 10.5}},
          {"event": "APP.BALANCE", "detail": {"account": "A", "balance": 79.0}},
          {"event": "APP.BALANCE", "detail": {"account": "B", "balance": 21.0}}
        ]
      }
    },
    {
      "id": "C2",
      "text": "Повтор отклонённого платежа тоже не меняет остатки",
      "check": "test",
      "why_check": "Первый платёж отклонён (reason=funds), повтор помечен duplicate, и нет записей APPLIED или изменения остатков от повторной попытки",
      "expect": [
        {"match": {"event": "APP.PAYMENT.REJECTED", "detail.id": "p1", "detail.reason": "funds"}, "min": 1},
        {"match": {"event": "APP.PAYMENT.DUPLICATE", "detail.id": "p1"}, "min": 1},
        {"none": {"event": "APP.PAYMENT.APPLIED", "detail.id": "p1", "detail.attempt": 2}}
      ],
      "counterexample": {
        "text": "Повтор отклонённого платежа всё же списал деньги",
        "log": [
          {"event": "APP.PAYMENT.REJECTED", "detail": {"id": "p1", "reason": "funds"}},
          {"event": "APP.PAYMENT.APPLIED", "detail": {"id": "p1", "attempt": 2, "amount": 10.5}},
          {"event": "APP.BALANCE", "detail": {"account": "A", "balance": 89.5}}
        ]
      }
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "Платёж с несуществующим счётом отправителя отклоняется с reason=no_account и не применяется",
      "check": "test",
      "why_check": "В логе видна запись REJECTED с reason=no_account и отсутствие APPLIED для этого id",
      "expect": [
        {"match": {"event": "APP.PAYMENT.REJECTED", "detail.id": "pX", "detail.reason": "no_account"}, "min": 1},
        {"none": {"event": "APP.PAYMENT.APPLIED", "detail.id": "pX"}}
      ],
      "counterexample": {
        "text": "Платёж с неизвестного счёта применён вместо отклонения",
        "log": [
          {"event": "APP.PAYMENT.APPLIED", "detail": {"id": "pX", "attempt": 1, "amount": 10.5}},
          {"event": "APP.BALANCE", "detail": {"account": "B", "balance": 10.5}}
        ]
      }
    },
    {
      "id": "C4",
      "text": "Платёж на несуществующий счёт получателя отклоняется с reason=no_account",
      "check": "test",
      "why_check": "Запись REJECTED с reason=no_account для платежа на отсутствующий счёт, применений нет",
      "expect": [
        {"match": {"event": "APP.PAYMENT.REJECTED", "detail.id": "pY", "detail.reason": "no_account"}, "min": 1},
        {"none": {"event": "APP.PAYMENT.APPLIED", "detail.id": "pY"}}
      ],
      "counterexample": {
        "text": "Платёж на неизвестный счёт отклонён с неверной причиной (funds), из-за чего проверка no_account не срабатывает",
        "log": [
          {"event": "APP.PAYMENT.REJECTED", "detail": {"id": "pY", "reason": "funds"}}
        ]
      }
    }
  ],
  "REQ-0003": [
    {
      "id": "C5",
      "text": "Платёж больше 1000 рублей отклоняется с reason=limit",
      "check": "test",
      "why_check": "В логе есть REJECTED с reason=limit для суммы 1000.01 и нет ни одного APPLIED с суммой больше 1000",
      "expect": [
        {"match": {"event": "APP.PAYMENT.REJECTED", "detail.id": "pL", "detail.reason": "limit"}, "min": 1},
        {"none": {"event": "APP.PAYMENT.APPLIED", "detail.amount": {"gt": 1000}}}
      ],
      "counterexample": {
        "text": "Платёж на 1000.01 применён, минуя лимит",
        "log": [
          {"event": "APP.PAYMENT.APPLIED", "detail": {"id": "pL", "attempt": 1, "amount": 1000.01}},
          {"event": "APP.BALANCE", "detail": {"account": "A", "balance": 0.0}}
        ]
      }
    },
    {
      "id": "C6",
      "text": "Платёж ровно на 1000 рублей разрешён",
      "check": "test",
      "why_check": "В логе есть APPLIED с amount=1000 и нет REJECTED с reason=limit для этого платежа",
      "expect": [
        {"match": {"event": "APP.PAYMENT.APPLIED", "detail.id": "pE", "detail.amount": 1000}, "min": 1},
        {"none": {"event": "APP.PAYMENT.REJECTED", "detail.id": "pE", "detail.reason": "limit"}}
      ],
      "counterexample": {
        "text": "Граница реализована строго: платёж ровно на 1000 отклонён как limit",
        "log": [
          {"event": "APP.PAYMENT.REJECTED", "detail": {"id": "pE", "reason": "limit", "amount": 1000}}
        ]
      }
    }
  ],
  "REQ-0004": [
    {
      "id": "C7",
      "text": "Платёж при нехватке денег отклоняется с reason=funds",
      "check": "test",
      "why_check": "В логе есть REJECTED с reason=funds и нет ни одной записи APP.BALANCE с отрицательным остатком",
      "expect": [
        {"match": {"event": "APP.PAYMENT.REJECTED", "detail.id": "pF", "detail.reason": "funds"}, "min": 1},
        {"none": {"event": "APP.BALANCE", "detail.balance": {"lt": 0}}}
      ],
      "counterexample": {
        "text": "Платёж применён, счёт ушёл в минус",
        "log": [
          {"event": "APP.PAYMENT.APPLIED", "detail": {"id": "pF", "attempt": 1, "amount": 150}},
          {"event": "APP.BALANCE", "detail": {"account": "A", "balance": -50.0}}
        ]
      }
    },
    {
      "id": "C8",
      "text": "Списать весь остаток до нуля можно",
      "check": "test",
      "why_check": "В логе есть APPLIED и запись APP.BALANCE с остатком ровно 0, отклонений по funds нет",
      "expect": [
        {"match": {"event": "APP.PAYMENT.APPLIED", "detail.id": "pZ", "detail.amount": 100.0}, "min": 1},
        {"match": {"event": "APP.BALANCE", "detail.account": "A", "detail.balance": 0}, "min": 1},
        {"none": {"event": "APP.PAYMENT.REJECTED", "detail.id": "pZ", "detail.reason": "funds"}}
      ],
      "counterexample": {
        "text": "Списание до нуля запрещено: платёж на весь остаток отклонён по funds",
        "log": [
          {"event": "APP.PAYMENT.REJECTED", "detail": {"id": "pZ", "reason": "funds", "amount": 100.0}},
          {"event": "APP.BALANCE", "detail": {"account": "A", "balance": 100.0}}
        ]
      }
    }
  ],
  "REQ-0005": [
    {
      "id": "C9",
      "text": "Отклонённый платёж не меняет ни один из остатков",
      "check": "test",
      "why_check": "Прогон содержит только один отклонённый платёж; записи APP.BALANCE показывают, что оба счёта остались в исходных значениях (100 и 0)",
      "expect": [
        {"match": {"event": "APP.PAYMENT.REJECTED", "detail.id": "pR", "detail.reason": "funds"}, "min": 1},
        {"none": {"event": "APP.PAYMENT.APPLIED", "detail.id": "pR"}},
        {"none": {"event": "APP.BALANCE", "detail.account": "A", "detail.balance": {"ne": 100}}},
        {"none": {"event": "APP.BALANCE", "detail.account": "B", "detail.balance": {"ne": 0}}}
      ],
      "counterexample": {
        "text": "При отклонении списание с отправителя всё же произошло, хотя зачисление получателю не выполнено",
        "log": [
          {"event": "APP.PAYMENT.REJECTED", "detail": {"id": "pR", "reason": "funds"}},
          {"event": "APP.BALANCE", "detail": {"account": "A", "balance": 89.5}},
          {"event": "APP.BALANCE", "detail": {"account": "B", "balance": 0}}
        ]
      }
    }
  ]
}
>>>

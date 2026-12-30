<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 16042, "completion_tokens": 5632, "total_tokens": 21674, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 458}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0052223, "allowance": 0.0052223, "tokens": {"input": 16042, "output": 5632, "reasoning": 458, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Платёж с повторным id помечается как duplicate и не меняет остатки",
      "check": "test",
      "why_check": "после повтора видны события DUPLICATE и балансы отправителя/получателя на прежних значениях; любое повторное списание или зачисление изменило бы балансы и проявилось в событиях APP.BALANCE",
      "expect": [
        {"match": {"event": "APP.PAYMENT.DUPLICATE", "detail.id": "p1a"}, "min": 1},
        {"match": {"event": "APP.BALANCE", "detail.account": "A1", "detail.balance": 89.5}, "min": 2},
        {"match": {"event": "APP.BALANCE", "detail.account": "B1", "detail.balance": 10.5}, "min": 2},
        {"none": {"event": "APP.BALANCE", "detail.account": "A1", "detail.balance": {"lt": 89.5}}},
        {"none": {"event": "APP.BALANCE", "detail.account": "B1", "detail.balance": {"gt": 10.5}}},
        {"none": {"event": "APP.PAYMENT.REJECTED", "detail.id": "p1a"}}
      ],
      "counterexample": {
        "text": "повторный платёж применился второй раз: баланс A1 уменьшился ещё на сумму платежа",
        "log": [
          {"event": "APP.PAYMENT.DONE", "detail": {"id": "p1a", "from": "A1", "to": "B1", "amount": 10.5}},
          {"event": "APP.BALANCE", "detail": {"account": "A1", "balance": 89.5}},
          {"event": "APP.BALANCE", "detail": {"account": "B1", "balance": 10.5}},
          {"event": "APP.PAYMENT.DONE", "detail": {"id": "p1a", "from": "A1", "to": "B1", "amount": 10.5}},
          {"event": "APP.BALANCE", "detail": {"account": "A1", "balance": 79.0}},
          {"event": "APP.BALANCE", "detail": {"account": "B1", "balance": 21.0}}
        ]
      }
    },
    {
      "id": "C2",
      "text": "Повтор отклонённого платежа тоже duplicate и не меняет остатки",
      "check": "test",
      "why_check": "первый платёж отклонён по нехватке средств, повтор должен дать DUPLICATE; балансы после повтора равны балансам до него, а событие проведения отсутствует",
      "expect": [
        {"match": {"event": "APP.PAYMENT.REJECTED", "detail.id": "p2a", "detail.reason": "funds"}, "min": 1},
        {"match": {"event": "APP.PAYMENT.DUPLICATE", "detail.id": "p2a"}, "min": 1},
        {"match": {"event": "APP.BALANCE", "detail.account": "A2", "detail.balance": 5.0}, "min": 2},
        {"match": {"event": "APP.BALANCE", "detail.account": "B2", "detail.balance": 0}, "min": 2},
        {"none": {"event": "APP.PAYMENT.DONE", "detail.id": "p2a"}},
        {"none": {"event": "APP.BALANCE", "detail.account": "A2", "detail.balance": {"lt": 5.0}}},
        {"none": {"event": "APP.BALANCE", "detail.account": "B2", "detail.balance": {"gt": 0}}}
      ],
      "counterexample": {
        "text": "повтор отклонённого платежа применён как обычный платёж: деньги списались",
        "log": [
          {"event": "APP.PAYMENT.REJECTED", "detail": {"id": "p2a", "reason": "funds"}},
          {"event": "APP.BALANCE", "detail": {"account": "A2", "balance": 5.0}},
          {"event": "APP.BALANCE", "detail": {"account": "B2", "balance": 0}},
          {"event": "APP.PAYMENT.DONE", "detail": {"id": "p2a", "from": "A2", "to": "B2", "amount": 10.0}},
          {"event": "APP.BALANCE", "detail": {"account": "A2", "balance": -5.0}},
          {"event": "APP.BALANCE", "detail": {"account": "B2", "balance": 10.0}}
        ]
      }
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "Платёж с несуществующим счётом-отправителем отклоняется с no_account",
      "check": "test",
      "why_check": "событие отклонения с reason=no_account видно в логе, событие проведения отсутствует, балансы не изменились",
      "expect": [
        {"match": {"event": "APP.PAYMENT.REJECTED", "detail.id": "p3a", "detail.reason": "no_account"}, "min": 1},
        {"match": {"event": "APP.BALANCE", "detail.account": "B3", "detail.balance": 0}, "min": 2},
        {"none": {"event": "APP.PAYMENT.DONE", "detail.id": "p3a"}},
        {"none": {"event": "APP.BALANCE", "detail.account": "B3", "detail.balance": {"gt": 0}}}
      ],
      "counterexample": {
        "text": "платёж с неизвестного счёта проведён вместо отклонения",
        "log": [
          {"event": "APP.PAYMENT.DONE", "detail": {"id": "p3a", "from": "X", "to": "B3", "amount": 10.0}},
          {"event": "APP.BALANCE", "detail": {"account": "B3", "balance": 10.0}}
        ]
      }
    },
    {
      "id": "C4",
      "text": "Платёж на несуществующий счёт-получатель отклоняется с no_account",
      "check": "test",
      "why_check": "событие отклонения с reason=no_account видно, баланс отправителя не изменился, события проведения нет",
      "expect": [
        {"match": {"event": "APP.PAYMENT.REJECTED", "detail.id": "p4a", "detail.reason": "no_account"}, "min": 1},
        {"match": {"event": "APP.BALANCE", "detail.account": "A4", "detail.balance": 100.0}, "min": 2},
        {"none": {"event": "APP.PAYMENT.DONE", "detail.id": "p4a"}},
        {"none": {"event": "APP.PAYMENT.REJECTED", "detail.id": "p4a", "detail.reason": {"ne": "no_account"}}},
        {"none": {"event": "APP.BALANCE", "detail.account": "A4", "detail.balance": {"lt": 100.0}}}
      ],
      "counterexample": {
        "text": "платёж на неизвестный счёт отклонён с неверной причиной funds",
        "log": [
          {"event": "APP.PAYMENT.REJECTED", "detail": {"id": "p4a", "reason": "funds"}},
          {"event": "APP.BALANCE", "detail": {"account": "A4", "balance": 100.0}}
        ]
      }
    }
  ],
  "REQ-0003": [
    {
      "id": "C5",
      "text": "Платёж ровно на 1000 рублей проходит",
      "check": "test",
      "why_check": "событие проведения с amount=1000 видно в логе, отклонения нет",
      "expect": [
        {"match": {"event": "APP.PAYMENT.DONE", "detail.id": "p5a", "detail.amount": 1000}, "min": 1},
        {"match": {"event": "APP.BALANCE", "detail.account": "A5", "detail.balance": 1000.0}, "min": 1},
        {"none": {"event": "APP.PAYMENT.REJECTED", "detail.id": "p5a"}}
      ],
      "counterexample": {
        "text": "платёж ровно на 1000 ошибочно отклонён по лимиту",
        "log": [
          {"event": "APP.PAYMENT.REJECTED", "detail": {"id": "p5a", "reason": "limit"}},
          {"event": "APP.BALANCE", "detail": {"account": "A5", "balance": 2000.0}}
        ]
      }
    },
    {
      "id": "C6",
      "text": "Платёж больше 1000 рублей отклоняется с limit",
      "check": "test",
      "why_check": "событие отклонения с reason=limit видно, остатки не изменились",
      "expect": [
        {"match": {"event": "APP.PAYMENT.REJECTED", "detail.id": "p6a", "detail.reason": "limit"}, "min": 1},
        {"match": {"event": "APP.BALANCE", "detail.account": "A6", "detail.balance": 2000.0}, "min": 2},
        {"none": {"event": "APP.PAYMENT.DONE", "detail.id": "p6a"}},
        {"none": {"event": "APP.BALANCE", "detail.account": "A6", "detail.balance": {"lt": 2000.0}}}
      ],
      "counterexample": {
        "text": "платёж на 1500 рублей проведён вместо отклонения по лимиту",
        "log": [
          {"event": "APP.PAYMENT.DONE", "detail": {"id": "p6a", "from": "A6", "to": "B6", "amount": 1500}},
          {"event": "APP.BALANCE", "detail": {"account": "A6", "balance": 500.0}},
          {"event": "APP.BALANCE", "detail": {"account": "B6", "balance": 1500.0}}
        ]
      }
    }
  ],
  "REQ-0004": [
    {
      "id": "C7",
      "text": "Платёж, списывающий счёт ровно до нуля, проходит",
      "check": "test",
      "why_check": "событие проведения видно, баланс отправителя стал 0",
      "expect": [
        {"match": {"event": "APP.PAYMENT.DONE", "detail.id": "p7a", "detail.amount": 100.0}, "min": 1},
        {"match": {"event": "APP.BALANCE", "detail.account": "A7", "detail.balance": 0}, "min": 1},
        {"none": {"event": "APP.PAYMENT.REJECTED", "detail.id": "p7a"}}
      ],
      "counterexample": {
        "text": "списание всего до нуля ошибочно отклонено как нехватка средств",
        "log": [
          {"event": "APP.PAYMENT.REJECTED", "detail": {"id": "p7a", "reason": "funds"}},
          {"event": "APP.BALANCE", "detail": {"account": "A7", "balance": 100.0}}
        ]
      }
    },
    {
      "id": "C8",
      "text": "Платёж при нехватке денег отклоняется с funds",
      "check": "test",
      "why_check": "событие отклонения с reason=funds видно, баланс отправителя не изменился",
      "expect": [
        {"match": {"event": "APP.PAYMENT.REJECTED", "detail.id": "p8a", "detail.reason": "funds"}, "min": 1},
        {"match": {"event": "APP.BALANCE", "detail.account": "A8", "detail.balance": 50.0}, "min": 2},
        {"none": {"event": "APP.PAYMENT.DONE", "detail.id": "p8a"}},
        {"none": {"event": "APP.BALANCE", "detail.account": "A8", "detail.balance": {"lt": 50.0}}}
      ],
      "counterexample": {
        "text": "платёж на 100 при балансе 50 проведён, баланс ушёл в минус",
        "log": [
          {"event": "APP.PAYMENT.DONE", "detail": {"id": "p8a", "from": "A8", "to": "B8", "amount": 100}},
          {"event": "APP.BALANCE", "detail": {"account": "A8", "balance": -50.0}},
          {"event": "APP.BALANCE", "detail": {"account": "B8", "balance": 100.0}}
        ]
      }
    }
  ],
  "REQ-0005": [
    {
      "id": "C9",
      "text": "Отклонённый платёж не меняет ни один остаток",
      "check": "test",
      "why_check": "события балансов до и после отклонённого платежа показывают одинаковые значения для всех счетов; любое списание или зачисление проявилось бы как баланс вне исходных значений",
      "expect": [
        {"match": {"event": "APP.PAYMENT.REJECTED", "detail.id": "p9a", "detail.reason": "funds"}, "min": 1},
        {"match": {"event": "APP.BALANCE", "detail.account": "A9", "detail.balance": 50.0}, "min": 2},
        {"match": {"event": "APP.BALANCE", "detail.account": "B9", "detail.balance": 0}, "min": 2},
        {"none": {"event": "APP.PAYMENT.DONE", "detail.id": "p9a"}},
        {"none": {"event": "APP.BALANCE", "detail.account": "A9", "detail.balance": {"ne": 50.0}}},
        {"none": {"event": "APP.BALANCE", "detail.account": "B9", "detail.balance": {"ne": 0}}}
      ],
      "counterexample": {
        "text": "при отклонении частично списана сумма с отправителя",
        "log": [
          {"event": "APP.BALANCE", "detail": {"account": "A9", "balance": 50.0}},
          {"event": "APP.BALANCE", "detail": {"account": "B9", "balance": 0}},
          {"event": "APP.PAYMENT.REJECTED", "detail": {"id": "p9a", "reason": "funds"}},
          {"event": "APP.BALANCE", "detail": {"account": "A9", "balance": 30.0}},
          {"event": "APP.BALANCE", "detail": {"account": "B9", "balance": 0}}
        ]
      }
    },
    {
      "id": "C10",
      "text": "Отклонённый платёж не зачисляет деньги получателю",
      "check": "test",
      "why_check": "баланс получателя до и после отклонённого платежа равен 0, событие проведения отсутствует; любое зачисление проявилось бы как баланс получателя больше 0",
      "expect": [
        {"match": {"event": "APP.PAYMENT.REJECTED", "detail.id": "p10a", "detail.reason": "no_account"}, "min": 1},
        {"match": {"event": "APP.BALANCE", "detail.account": "A10", "detail.balance": 100.0}, "min": 2},
        {"match": {"event": "APP.BALANCE", "detail.account": "B10", "detail.balance": 0}, "min": 2},
        {"none": {"event": "APP.PAYMENT.DONE", "detail.id": "p10a"}},
        {"none": {"event": "APP.BALANCE", "detail.account": "B10", "detail.balance": {"gt": 0}}},
        {"none": {"event": "APP.BALANCE", "detail.account": "A10", "detail.balance": {"lt": 100.0}}}
      ],
      "counterexample": {
        "text": "при отклонении по no_account получателю ошибочно зачислена сумма",
        "log": [
          {"event": "APP.BALANCE", "detail": {"account": "A10", "balance": 100.0}},
          {"event": "APP.BALANCE", "detail": {"account": "B10", "balance": 0}},
          {"event": "APP.PAYMENT.REJECTED", "detail": {"id": "p10a", "reason": "no_account"}},
          {"event": "APP.BALANCE", "detail": {"account": "A10", "balance": 100.0}},
          {"event": "APP.BALANCE", "detail": {"account": "B10", "balance": 10.5}}
        ]
      }
    }
  ]
}
>>>

<<<FILE src/app.py
from src.log import emit

LIMIT = 1000.0


def solve(data: dict) -> dict:
    balances = dict(data.get("accounts", {}))
    seen = set()
    results = []

    for account, balance in balances.items():
        emit("M-APP", "APP.BALANCE", "c-1", level="INFO", req=["REQ-0005"],
             detail={"account": account, "balance": balance})

    for payment in data.get("payments", []):
        pid = payment["id"]
        src = payment["from"]
        dst = payment["to"]
        amount = float(payment["amount"])
        req = ["REQ-0001", "REQ-0002", "REQ-0003", "REQ-0004", "REQ-0005"]

        if pid in seen:
            emit("M-APP", "APP.PAYMENT.DUPLICATE", "c-1", level="INFO", req=["REQ-0001"],
                 detail={"id": pid, "from": src, "to": dst, "amount": amount})
            results.append({"id": pid, "status": "duplicate", "reason": None})
        else:
            seen.add(pid)

            reason = None
            if src not in balances or dst not in balances:
                reason = "no_account"
            elif amount > LIMIT:
                reason = "limit"
            elif balances[src] < amount:
                reason = "funds"

            if reason is not None:
                emit("M-APP", "APP.PAYMENT.REJECTED", "c-1", level="INFO", req=req,
                     detail={"id": pid, "from": src, "to": dst, "amount": amount, "reason": reason})
                results.append({"id": pid, "status": "rejected", "reason": reason})
            else:
                balances[src] -= amount
                balances[dst] += amount
                emit("M-APP", "APP.PAYMENT.DONE", "c-1", level="INFO", req=req,
                     detail={"id": pid, "from": src, "to": dst, "amount": amount})
                results.append({"id": pid, "status": "done", "reason": None})

        for account, balance in balances.items():
            emit("M-APP", "APP.BALANCE", "c-1", level="INFO", req=["REQ-0005"],
                 detail={"account": account, "balance": balance})

    return {"balances": balances, "results": results}
>>>

<<<FILE scenario.json
[
  {
    "accounts": {"A1": 100.0, "B1": 0},
    "payments": [
      {"id": "p1a", "from": "A1", "to": "B1", "amount": 10.5},
      {"id": "p1a", "from": "A1", "to": "B1", "amount": 10.5}
    ]
  },
  {
    "accounts": {"A2": 5.0, "B2": 0},
    "payments": [
      {"id": "p2a", "from": "A2", "to": "B2", "amount": 10.0},
      {"id": "p2a", "from": "A2", "to": "B2", "amount": 10.0}
    ]
  },
  {
    "accounts": {"A3": 100.0, "B3": 0},
    "payments": [
      {"id": "p3a", "from": "X", "to": "B3", "amount": 10.0}
    ]
  },
  {
    "accounts": {"A4": 100.0, "B4": 0},
    "payments": [
      {"id": "p4a", "from": "A4", "to": "X", "amount": 10.0}
    ]
  },
  {
    "accounts": {"A5": 2000.0, "B5": 0},
    "payments": [
      {"id": "p5a", "from": "A5", "to": "B5", "amount": 1000}
    ]
  },
  {
    "accounts": {"A6": 2000.0, "B6": 0},
    "payments": [
      {"id": "p6a", "from": "A6", "to": "B6", "amount": 1500}
    ]
  },
  {
    "accounts": {"A7": 100.0, "B7": 0},
    "payments": [
      {"id": "p7a", "from": "A7", "to": "B7", "amount": 100.0}
    ]
  },
  {
    "accounts": {"A8": 50.0, "B8": 0},
    "payments": [
      {"id": "p8a", "from": "A8", "to": "B8", "amount": 100.0}
    ]
  },
  {
    "accounts": {"A9": 50.0, "B9": 0},
    "payments": [
      {"id": "p9a", "from": "A9", "to": "B9", "amount": 100.0}
    ]
  },
  {
    "accounts": {"A10": 100.0, "B10": 0},
    "payments": [
      {"id": "p10a", "from": "A10", "to": "X", "amount": 10.0}
    ]
  }
]
>>>

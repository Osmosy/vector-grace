<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 6278, "completion_tokens": 4423, "total_tokens": 10701, "prompt_tokens_details": {"cached_tokens": 3360}, "completion_tokens_details": {"reasoning_tokens": 181}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00275, "allowance": 0.00275, "tokens": {"input": 2918, "output": 4423, "reasoning": 181, "cache_read": 3360, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Платёж с повторным id помечается как duplicate и не меняет остатки",
      "check": "test",
      "why_check": "в логе видны события остатков до и после повтора и статус duplicate; если остатки изменились, значения балансов в событиях это покажут",
      "expect": [
        {"match": {"event": "APP.PAYMENT.DUPLICATE", "detail.id": "dup1"}, "min": 1},
        {"match": {"event": "APP.BALANCE", "detail.account": "A", "detail.balance": 89.5}, "min": 1},
        {"none": {"event": "APP.PAYMENT.DONE", "detail.id": "dup1"}},
        {"none": {"event": "APP.PAYMENT.REJECTED", "detail.id": "dup1"}}
      ],
      "counterexample": {
        "text": "повторный платёж применился второй раз: баланс A уменьшился ещё на сумму платежа",
        "log": [
          {"event": "APP.PAYMENT.DONE", "detail": {"id": "p1", "from": "A", "to": "B", "amount": 10.5}},
          {"event": "APP.BALANCE", "detail": {"account": "A", "balance": 89.5}},
          {"event": "APP.BALANCE", "detail": {"account": "B", "balance": 10.5}},
          {"event": "APP.PAYMENT.DONE", "detail": {"id": "dup1", "from": "A", "to": "B", "amount": 10.5}},
          {"event": "APP.BALANCE", "detail": {"account": "A", "balance": 79.0}},
          {"event": "APP.BALANCE", "detail": {"account": "B", "balance": 21.0}}
        ]
      }
    },
    {
      "id": "C2",
      "text": "Повтор отклонённого платежа тоже duplicate и не меняет остатки",
      "check": "test",
      "why_check": "первый платёж отклонён (нет денег), повтор должен быть duplicate; балансы после повтора равны балансам до него",
      "expect": [
        {"match": {"event": "APP.PAYMENT.REJECTED", "detail.id": "p1", "detail.reason": "funds"}, "min": 1},
        {"match": {"event": "APP.PAYMENT.DUPLICATE", "detail.id": "p1"}, "min": 1},
        {"match": {"event": "APP.BALANCE", "detail.account": "A", "detail.balance": 5.0}, "min": 2},
        {"none": {"event": "APP.PAYMENT.DONE", "detail.id": "p1"}}
      ],
      "counterexample": {
        "text": "повтор отклонённого платежа снова отклонён с новой причиной вместо duplicate",
        "log": [
          {"event": "APP.PAYMENT.REJECTED", "detail": {"id": "p1", "reason": "funds"}},
          {"event": "APP.PAYMENT.REJECTED", "detail": {"id": "p1", "reason": "funds"}},
          {"event": "APP.BALANCE", "detail": {"account": "A", "balance": 5.0}}
        ]
      }
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "Платёж с несуществующим счётом-отправителем отклоняется с no_account",
      "check": "test",
      "why_check": "событие отклонения с reason=no_account видно в логе, событие проведения отсутствует",
      "expect": [
        {"match": {"event": "APP.PAYMENT.REJECTED", "detail.id": "p1", "detail.reason": "no_account"}, "min": 1},
        {"none": {"event": "APP.PAYMENT.DONE", "detail.id": "p1"}}
      ],
      "counterexample": {
        "text": "платёж с неизвестного счёта проведён вместо отклонения",
        "log": [
          {"event": "APP.PAYMENT.DONE", "detail": {"id": "p1", "from": "X", "to": "B", "amount": 10.0}},
          {"event": "APP.BALANCE", "detail": {"account": "B", "balance": 10.0}}
        ]
      }
    },
    {
      "id": "C4",
      "text": "Платёж на несуществующий счёт-получатель отклоняется с no_account",
      "check": "test",
      "why_check": "событие отклонения с reason=no_account видно, баланс отправителя не изменился",
      "expect": [
        {"match": {"event": "APP.PAYMENT.REJECTED", "detail.id": "p1", "detail.reason": "no_account"}, "min": 1},
        {"match": {"event": "APP.BALANCE", "detail.account": "A", "detail.balance": 100.0}, "min": 2},
        {"none": {"event": "APP.PAYMENT.DONE", "detail.id": "p1"}}
      ],
      "counterexample": {
        "text": "платёж на неизвестный счёт отклонён с неверной причиной funds",
        "log": [
          {"event": "APP.PAYMENT.REJECTED", "detail": {"id": "p1", "reason": "funds"}},
          {"event": "APP.BALANCE", "detail": {"account": "A", "balance": 100.0}}
        ]
      }
    }
  ],
  "REQ-0003": [
    {
      "id": "C5",
      "text": "Платёж ровно на 1000 рублей проходит",
      "check": "test",
      "why_check": "событие проведения с amount=1000 видно в логе",
      "expect": [
        {"match": {"event": "APP.PAYMENT.DONE", "detail.id": "p1", "detail.amount": 1000}, "min": 1},
        {"none": {"event": "APP.PAYMENT.REJECTED", "detail.id": "p1"}}
      ],
      "counterexample": {
        "text": "платёж ровно на 1000 ошибочно отклонён по лимиту",
        "log": [
          {"event": "APP.PAYMENT.REJECTED", "detail": {"id": "p1", "reason": "limit"}},
          {"event": "APP.BALANCE", "detail": {"account": "A", "balance": 2000.0}}
        ]
      }
    },
    {
      "id": "C6",
      "text": "Платёж больше 1000 рублей отклоняется с limit",
      "check": "test",
      "why_check": "событие отклонения с reason=limit видно, остатки не изменились",
      "expect": [
        {"match": {"event": "APP.PAYMENT.REJECTED", "detail.id": "p2", "detail.reason": "limit"}, "min": 1},
        {"match": {"event": "APP.BALANCE", "detail.account": "A", "detail.balance": 1000.0}, "min": 2},
        {"none": {"event": "APP.PAYMENT.DONE", "detail.id": "p2"}}
      ],
      "counterexample": {
        "text": "платёж на 1500 рублей проведён вместо отклонения по лимиту",
        "log": [
          {"event": "APP.PAYMENT.DONE", "detail": {"id": "p2", "from": "A", "to": "B", "amount": 1500}},
          {"event": "APP.BALANCE", "detail": {"account": "A", "balance": 500.0}},
          {"event": "APP.BALANCE", "detail": {"account": "B", "balance": 1500.0}}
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
        {"match": {"event": "APP.PAYMENT.DONE", "detail.id": "p1", "detail.amount": 100.0}, "min": 1},
        {"match": {"event": "APP.BALANCE", "detail.account": "A", "detail.balance": 0}, "min": 1},
        {"none": {"event": "APP.PAYMENT.REJECTED", "detail.id": "p1"}}
      ],
      "counterexample": {
        "text": "списание всего до нуля ошибочно отклонено как нехватка средств",
        "log": [
          {"event": "APP.PAYMENT.REJECTED", "detail": {"id": "p1", "reason": "funds"}},
          {"event": "APP.BALANCE", "detail": {"account": "A", "balance": 100.0}}
        ]
      }
    },
    {
      "id": "C8",
      "text": "Платёж при нехватке денег отклоняется с funds",
      "check": "test",
      "why_check": "событие отклонения с reason=funds видно, баланс отправителя не изменился",
      "expect": [
        {"match": {"event": "APP.PAYMENT.REJECTED", "detail.id": "p1", "detail.reason": "funds"}, "min": 1},
        {"match": {"event": "APP.BALANCE", "detail.account": "A", "detail.balance": 50.0}, "min": 2},
        {"none": {"event": "APP.PAYMENT.DONE", "detail.id": "p1"}}
      ],
      "counterexample": {
        "text": "платёж на 100 при балансе 50 проведён, баланс ушёл в минус",
        "log": [
          {"event": "APP.PAYMENT.DONE", "detail": {"id": "p1", "from": "A", "to": "B", "amount": 100}},
          {"event": "APP.BALANCE", "detail": {"account": "A", "balance": -50.0}},
          {"event": "APP.BALANCE", "detail": {"account": "B", "balance": 100.0}}
        ]
      }
    }
  ],
  "REQ-0005": [
    {
      "id": "C9",
      "text": "Отклонённый платёж не меняет ни один остаток",
      "check": "test",
      "why_check": "события балансов до и после отклонённого платежа показывают одинаковые значения для всех счетов",
      "expect": [
        {"match": {"event": "APP.PAYMENT.REJECTED", "detail.id": "p1", "detail.reason": "funds"}, "min": 1},
        {"match": {"event": "APP.BALANCE", "detail.account": "A", "detail.balance": 50.0}, "min": 2},
        {"match": {"event": "APP.BALANCE", "detail.account": "B", "detail.balance": 0}, "min": 2},
        {"none": {"event": "APP.PAYMENT.DONE", "detail.id": "p1"}}
      ],
      "counterexample": {
        "text": "при отклонении частично списана сумма с отправителя",
        "log": [
          {"event": "APP.BALANCE", "detail": {"account": "A", "balance": 50.0}},
          {"event": "APP.BALANCE", "detail": {"account": "B", "balance": 0}},
          {"event": "APP.PAYMENT.REJECTED", "detail": {"id": "p1", "reason": "funds"}},
          {"event": "APP.BALANCE", "detail": {"account": "A", "balance": 30.0}},
          {"event": "APP.BALANCE", "detail": {"account": "B", "balance": 0}}
        ]
      }
    },
    {
      "id": "C10",
      "text": "Отклонённый платёж не зачисляет деньги получателю",
      "check": "test",
      "why_check": "баланс получателя до и после отклонённого платежа равен 0, событие проведения отсутствует",
      "expect": [
        {"match": {"event": "APP.PAYMENT.REJECTED", "detail.id": "p1", "detail.reason": "no_account"}, "min": 1},
        {"match": {"event": "APP.BALANCE", "detail.account": "A", "detail.balance": 100.0}, "min": 2},
        {"match": {"event": "APP.BALANCE", "detail.account": "B", "detail.balance": 0}, "min": 2},
        {"none": {"event": "APP.PAYMENT.DONE", "detail.id": "p1"}}
      ],
      "counterexample": {
        "text": "при отклонении по no_account получателю ошибочно зачислена сумма",
        "log": [
          {"event": "APP.BALANCE", "detail": {"account": "A", "balance": 100.0}},
          {"event": "APP.BALANCE", "detail": {"account": "B", "balance": 0}},
          {"event": "APP.PAYMENT.REJECTED", "detail": {"id": "p1", "reason": "no_account"}},
          {"event": "APP.BALANCE", "detail": {"account": "A", "balance": 100.0}},
          {"event": "APP.BALANCE", "detail": {"account": "B", "balance": 10.5}}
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
            continue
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
    "accounts": {"A": 100.0, "B": 0},
    "payments": [
      {"id": "p1", "from": "A", "to": "B", "amount": 10.5},
      {"id": "dup1", "from": "A", "to": "B", "amount": 10.5},
      {"id": "dup1", "from": "A", "to": "B", "amount": 10.5}
    ]
  },
  {
    "accounts": {"A": 5.0, "B": 0},
    "payments": [
      {"id": "p1", "from": "A", "to": "B", "amount": 10.0},
      {"id": "p1", "from": "A", "to": "B", "amount": 10.0}
    ]
  },
  {
    "accounts": {"A": 100.0, "B": 0},
    "payments": [
      {"id": "p1", "from": "X", "to": "B", "amount": 10.0}
    ]
  },
  {
    "accounts": {"A": 100.0, "B": 0},
    "payments": [
      {"id": "p1", "from": "A", "to": "X", "amount": 10.0}
    ]
  },
  {
    "accounts": {"A": 2000.0, "B": 0},
    "payments": [
      {"id": "p1", "from": "A", "to": "B", "amount": 1000},
      {"id": "p2", "from": "A", "to": "B", "amount": 1500}
    ]
  },
  {
    "accounts": {"A": 100.0, "B": 0},
    "payments": [
      {"id": "p1", "from": "A", "to": "B", "amount": 100.0}
    ]
  },
  {
    "accounts": {"A": 50.0, "B": 0},
    "payments": [
      {"id": "p1", "from": "A", "to": "B", "amount": 100.0}
    ]
  },
  {
    "accounts": {"A": 50.0, "B": 0},
    "payments": [
      {"id": "p1", "from": "A", "to": "B", "amount": 100.0},
      {"id": "p2", "from": "A", "to": "X", "amount": 10.0}
    ]
  }
]
>>>

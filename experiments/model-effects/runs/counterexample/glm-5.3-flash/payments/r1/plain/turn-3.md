<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 3721, "completion_tokens": 2793, "total_tokens": 6514, "prompt_tokens_details": {"cached_tokens": 2240}, "completion_tokens_details": {"reasoning_tokens": 261}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00168585, "allowance": 0.00168585, "tokens": {"input": 1481, "output": 2793, "reasoning": 261, "cache_read": 2240, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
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
        {"match": {"event": "APP.FINAL.BALANCE", "detail.account": "C", "detail.balance": 0}, "min": 1}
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
        {"none": {"event": "APP.BALANCE.CHANGED", "detail.payment_id": {"in": ["p2", "p3", "p4", "p5", "p7"]}}}
      ]
    }
  ]
}
>>>

<<<FILE src/app.py
from src.log import emit


def solve(data: dict) -> dict:
    accounts = {k: float(v) for k, v in data.get("accounts", {}).items()}
    results = []
    seen = set()

    for attempt, payment in enumerate(data.get("payments", []), start=1):
        pid = payment.get("id")
        src = payment.get("from")
        dst = payment.get("to")
        amount = float(payment.get("amount", 0))

        if pid in seen:
            emit("M-APP", "APP.PAYMENT.STATUS", "c-1", level="INFO",
                 req=["REQ-0001"], detail={"id": pid, "status": "duplicate", "reason": None, "amount": amount})
            results.append({"id": pid, "status": "duplicate", "reason": None})
            continue
        seen.add(pid)

        if src not in accounts or dst not in accounts:
            emit("M-APP", "APP.PAYMENT.STATUS", "c-1", level="INFO",
                 req=["REQ-0002", "REQ-0005"], detail={"id": pid, "status": "rejected", "reason": "no_account", "amount": amount})
            results.append({"id": pid, "status": "rejected", "reason": "no_account"})
            continue

        if amount > 1000:
            emit("M-APP", "APP.PAYMENT.STATUS", "c-1", level="INFO",
                 req=["REQ-0003", "REQ-0005"], detail={"id": pid, "status": "rejected", "reason": "limit", "amount": amount})
            results.append({"id": pid, "status": "rejected", "reason": "limit"})
            continue

        if accounts[src] < amount:
            emit("M-APP", "APP.PAYMENT.STATUS", "c-1", level="INFO",
                 req=["REQ-0004", "REQ-0005"], detail={"id": pid, "status": "rejected", "reason": "funds", "amount": amount})
            results.append({"id": pid, "status": "rejected", "reason": "funds"})
            continue

        accounts[src] -= amount
        accounts[dst] += amount
        emit("M-APP", "APP.BALANCE.CHANGED", "c-1", level="INFO",
             req=["REQ-0003", "REQ-0004"],
             detail={"payment_id": pid, "account": src, "delta": -amount, "attempt": attempt})
        emit("M-APP", "APP.BALANCE.CHANGED", "c-1", level="INFO",
             req=["REQ-0004"],
             detail={"payment_id": pid, "account": dst, "delta": amount, "attempt": attempt})
        emit("M-APP", "APP.PAYMENT.STATUS", "c-1", level="INFO",
             req=["REQ-0003", "REQ-0004"], detail={"id": pid, "status": "done", "reason": None, "amount": amount})
        results.append({"id": pid, "status": "done", "reason": None})

    for account, balance in accounts.items():
        emit("M-APP", "APP.FINAL.BALANCE", "c-1", level="INFO",
             req=["REQ-0004"], detail={"account": account, "balance": balance})

    return {"balances": accounts, "results": results}
>>>

<<<FILE scenario.json
[
  {
    "accounts": {"A": 1500.0, "B": 0, "C": 50.0},
    "payments": [
      {"id": "p1", "from": "A", "to": "B", "amount": 10.5},
      {"id": "p1", "from": "A", "to": "B", "amount": 10.5},
      {"id": "p2", "from": "C", "to": "A", "amount": 100.0},
      {"id": "p2", "from": "C", "to": "A", "amount": 100.0},
      {"id": "p3", "from": "X", "to": "A", "amount": 10.0},
      {"id": "p4", "from": "A", "to": "Y", "amount": 10.0},
      {"id": "p5", "from": "A", "to": "B", "amount": 1000.01},
      {"id": "p6", "from": "A", "to": "B", "amount": 1000.0},
      {"id": "p7", "from": "C", "to": "A", "amount": 100.0},
      {"id": "p8", "from": "C", "to": "B", "amount": 50.0}
    ]
  }
]
>>>

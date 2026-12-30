<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 2450, "completion_tokens": 1374, "total_tokens": 3824, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 323}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0010545, "allowance": 0.0010545, "tokens": {"input": 2450, "output": 1374, "reasoning": 323, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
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

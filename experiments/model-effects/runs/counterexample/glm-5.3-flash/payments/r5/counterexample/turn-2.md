<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 3531, "completion_tokens": 2739, "total_tokens": 6270, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 1735}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00189915, "allowance": 0.00189915, "tokens": {"input": 3531, "output": 2739, "reasoning": 1735, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from src.log import emit


def solve(data: dict) -> dict:
    accounts = dict(data.get("accounts", {}))
    payments = data.get("payments", [])

    emit("M-APP", "BALANCE.SNAPSHOT", "c-1", level="INFO",
         req=["REQ-0005"], detail=dict(accounts))

    results = []
    seen = set()
    for payment in payments:
        pid = payment.get("id")
        src = payment.get("from")
        dst = payment.get("to")
        amount = payment.get("amount")

        if pid in seen:
            emit("M-APP", "PAY.DUPLICATE", "c-1", level="INFO",
                 req=["REQ-0001"], detail={"id": pid})
            results.append({"id": pid, "status": "duplicate", "reason": None})
            continue
        seen.add(pid)

        if src not in accounts or dst not in accounts:
            emit("M-APP", "PAY.REJECTED", "c-1", level="INFO",
                 req=["REQ-0002", "REQ-0005"],
                 detail={"id": pid, "attempt": 1, "reason": "no_account",
                         "from": src, "to": dst, "amount": amount})
            results.append({"id": pid, "status": "rejected", "reason": "no_account"})
            continue

        if amount > 1000:
            emit("M-APP", "PAY.REJECTED", "c-1", level="INFO",
                 req=["REQ-0003", "REQ-0005"],
                 detail={"id": pid, "attempt": 1, "reason": "limit",
                         "from": src, "to": dst, "amount": amount})
            results.append({"id": pid, "status": "rejected", "reason": "limit"})
            continue

        if accounts[src] < amount:
            emit("M-APP", "PAY.REJECTED", "c-1", level="INFO",
                 req=["REQ-0004", "REQ-0005"],
                 detail={"id": pid, "attempt": 1, "reason": "funds",
                         "from": src, "to": dst, "amount": amount,
                         "balance_from_before": accounts[src]})
            results.append({"id": pid, "status": "rejected", "reason": "funds"})
            continue

        accounts[src] = accounts[src] - amount
        accounts[dst] = accounts[dst] + amount
        emit("M-APP", "PAY.DONE", "c-1", level="INFO",
             req=["REQ-0003", "REQ-0004"],
             detail={"id": pid, "attempt": 1, "from": src, "to": dst,
                     "amount": amount, "balance_from_after": accounts[src]})
        results.append({"id": pid, "status": "done", "reason": None})

    return {"balances": accounts, "results": results}
>>>

<<<FILE scenario.json
[
  {
    "accounts": {"A": 100.0, "B": 0},
    "payments": [
      {"id": "p1", "from": "A", "to": "B", "amount": 10.5},
      {"id": "p1", "from": "A", "to": "B", "amount": 10.5},
      {"id": "p3", "from": "A", "to": "B", "amount": 1500},
      {"id": "p4", "from": "B", "to": "A", "amount": 20}
    ]
  },
  {
    "accounts": {"A": 100.0, "B": 0},
    "payments": [
      {"id": "p1", "from": "X", "to": "B", "amount": 10},
      {"id": "p2", "from": "A", "to": "Z", "amount": 10}
    ]
  },
  {
    "accounts": {"A": 1000, "B": 0},
    "payments": [
      {"id": "p1", "from": "A", "to": "B", "amount": 1000}
    ]
  },
  {
    "accounts": {"A": 5, "B": 0},
    "payments": [
      {"id": "p1", "from": "A", "to": "B", "amount": 10},
      {"id": "p1", "from": "A", "to": "B", "amount": 10}
    ]
  }
]
>>>

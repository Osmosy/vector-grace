<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 2439, "completion_tokens": 1273, "total_tokens": 3712, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 173}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00100235, "allowance": 0.00100235, "tokens": {"input": 2439, "output": 1273, "reasoning": 173, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from src.log import emit


def solve(data: dict) -> dict:
    balances = {k: float(v) for k, v in data["accounts"].items()}
    seen = set()
    results = []

    for payment in data["payments"]:
        pid = payment["id"]
        src = payment["from"]
        dst = payment["to"]
        amount = float(payment["amount"])

        if pid in seen:
            emit("M-APP", "APP.PAYMENT.DUPLICATE", pid, level="INFO",
                 req=["REQ-0001"], detail={"id": pid})
            emit("M-APP", "APP.BALANCES.AFTER_DUPLICATE", pid, level="INFO",
                 req=["REQ-0001"], detail={"id": pid, "balances": dict(balances)})
            results.append({"id": pid, "status": "duplicate", "reason": None})
            continue

        seen.add(pid)

        if src not in balances or dst not in balances:
            emit("M-APP", "APP.PAYMENT.REJECTED", pid, level="INFO",
                 req=["REQ-0002"],
                 detail={"id": pid, "reason": "no_account",
                         "side": "from" if src not in balances else "to",
                         "amount": amount, "payment_status": "rejected"})
            results.append({"id": pid, "status": "rejected", "reason": "no_account"})
            continue

        if amount > 1000:
            emit("M-APP", "APP.PAYMENT.REJECTED", pid, level="INFO",
                 req=["REQ-0003"],
                 detail={"id": pid, "reason": "limit", "amount": amount,
                         "payment_status": "rejected"})
            results.append({"id": pid, "status": "rejected", "reason": "limit"})
            continue

        if balances[src] < amount:
            emit("M-APP", "APP.PAYMENT.REJECTED", pid, level="INFO",
                 req=["REQ-0004"],
                 detail={"id": pid, "reason": "funds", "amount": amount,
                         "payment_status": "rejected"})
            results.append({"id": pid, "status": "rejected", "reason": "funds"})
            continue

        balances[src] -= amount
        balances[dst] += amount
        emit("M-APP", "APP.BALANCE.CHANGED", pid, level="INFO",
             req=["REQ-0001", "REQ-0005"],
             detail={"id": pid, "due_to": pid, "payment_status": "done",
                     "amount": amount, "from": src, "to": dst})
        emit("M-APP", "APP.PAYMENT.DONE", pid, level="INFO",
             req=["REQ-0003", "REQ-0004"],
             detail={"id": pid, "amount": amount,
                     "from_balance_after": balances[src],
                     "to_balance_after": balances[dst]})
        results.append({"id": pid, "status": "done", "reason": None})

    emit("M-APP", "APP.BALANCES.FINAL", "final", level="INFO",
         req=["REQ-0005"], detail={"balances": dict(balances)})

    return {"balances": balances, "results": results}
>>>

<<<FILE scenario.json
[
  {
    "accounts": {"A": 100.0, "B": 0},
    "payments": [
      {"id": "p1", "from": "A", "to": "B", "amount": 10.5},
      {"id": "p1", "from": "A", "to": "B", "amount": 10.5}
    ]
  },
  {
    "accounts": {"A": 100.0, "B": 0},
    "payments": [
      {"id": "p_no_funds", "from": "A", "to": "B", "amount": 200.0},
      {"id": "p_no_funds", "from": "A", "to": "B", "amount": 200.0}
    ]
  },
  {
    "accounts": {"A": 100.0, "B": 0},
    "payments": [
      {"id": "p_missing_from", "from": "X", "to": "B", "amount": 5.0},
      {"id": "p_missing_to", "from": "A", "to": "Y", "amount": 5.0}
    ]
  },
  {
    "accounts": {"A": 100.0, "B": 0},
    "payments": [
      {"id": "p_over_limit", "from": "A", "to": "B", "amount": 1500.0}
    ]
  },
  {
    "accounts": {"A": 1000.0, "B": 0},
    "payments": [
      {"id": "p_exact_1000", "from": "A", "to": "B", "amount": 1000.0}
    ]
  }
]
>>>

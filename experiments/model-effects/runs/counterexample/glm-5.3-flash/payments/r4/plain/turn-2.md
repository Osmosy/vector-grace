<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 2367, "completion_tokens": 1829, "total_tokens": 4196, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 757}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00126955, "allowance": 0.00126955, "tokens": {"input": 2367, "output": 1829, "reasoning": 757, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from src.log import emit

LIMIT = 1000.0


def solve(data: dict) -> dict:
    balances = dict(data.get("accounts", {}))
    seen = set()
    results = []
    counter = {}

    for payment in data.get("payments", []):
        pid = payment.get("id")
        src = payment.get("from")
        dst = payment.get("to")
        amount = payment.get("amount")
        attempt = counter.get(pid, 0) + 1
        counter[pid] = attempt

        if pid in seen:
            emit("M-APP", "APP.PAYMENT.DUPLICATE", "c-1", level="INFO",
                 req=["REQ-0001", "REQ-0005"],
                 detail={"id": pid, "status": "duplicate", "amount": amount})
            results.append({"id": pid, "status": "duplicate", "reason": None})
            continue

        seen.add(pid)

        if src not in balances or dst not in balances:
            missing_side = "from" if src not in balances else "to"
            emit("M-APP", "APP.PAYMENT.REJECTED", "c-1", level="INFO",
                 req=["REQ-0002", "REQ-0005"],
                 detail={"id": pid, "reason": "no_account", "missing_side": missing_side,
                         "amount": amount, "status": "rejected"})
            results.append({"id": pid, "status": "rejected", "reason": "no_account"})
            continue

        if amount > LIMIT:
            emit("M-APP", "APP.PAYMENT.REJECTED", "c-1", level="INFO",
                 req=["REQ-0003", "REQ-0005"],
                 detail={"id": pid, "reason": "limit", "amount": amount, "status": "rejected"})
            results.append({"id": pid, "status": "rejected", "reason": "limit"})
            continue

        if balances[src] < amount:
            emit("M-APP", "APP.PAYMENT.REJECTED", "c-1", level="INFO",
                 req=["REQ-0004", "REQ-0005"],
                 detail={"id": pid, "reason": "funds", "amount": amount, "status": "rejected"})
            results.append({"id": pid, "status": "rejected", "reason": "funds"})
            continue

        balances[src] -= amount
        balances[dst] += amount
        left_zero = balances[src] == 0
        emit("M-APP", "APP.PAYMENT.DONE", "c-1", level="INFO",
             req=["REQ-0003", "REQ-0004"],
             detail={"id": pid, "amount": amount, "left_zero": left_zero, "status": "done"})
        emit("M-APP", "APP.BALANCE.CHANGE", "c-1", level="INFO",
             req=["REQ-0005"],
             detail={"payment_id": pid, "attempt": attempt, "new_balance": balances[src],
                     "status": "done"})
        results.append({"id": pid, "status": "done", "reason": None})

    return {"balances": balances, "results": results}
>>>

<<<FILE scenario.json
[
  {
    "accounts": {"A": 100.0, "B": 0},
    "payments": [
      {"id": "p1", "from": "A", "to": "B", "amount": 10.5}
    ]
  },
  {
    "accounts": {"A": 0, "B": 0},
    "payments": [
      {"id": "p1", "from": "A", "to": "B", "amount": 10.0},
      {"id": "p1", "from": "A", "to": "B", "amount": 10.0}
    ]
  },
  {
    "accounts": {"A": 50.0},
    "payments": [
      {"id": "n1", "from": "X", "to": "A", "amount": 5.0},
      {"id": "n2", "from": "A", "to": "Y", "amount": 5.0}
    ]
  },
  {
    "accounts": {"A": 2000.0, "B": 0},
    "payments": [
      {"id": "l1", "from": "A", "to": "B", "amount": 1000.0},
      {"id": "l2", "from": "A", "to": "B", "amount": 1000.01}
    ]
  },
  {
    "accounts": {"A": 500.0, "B": 0},
    "payments": [
      {"id": "z1", "from": "A", "to": "B", "amount": 500.0}
    ]
  }
]
>>>

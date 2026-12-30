<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 3556, "completion_tokens": 1471, "total_tokens": 5027, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 506}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0012689, "allowance": 0.0012689, "tokens": {"input": 3556, "output": 1471, "reasoning": 506, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from src.log import emit


def solve(data: dict) -> dict:
    accounts = {k: float(v) for k, v in data.get("accounts", {}).items()}
    seen = set()
    results = []

    for payment in data.get("payments", []):
        pid = payment.get("id")
        src = payment.get("from")
        dst = payment.get("to")
        amount = float(payment.get("amount", 0))

        if pid in seen:
            emit("M-APP", "APP.PAYMENT.DUPLICATE", "c-1", level="INFO",
                 req=["REQ-0001"], detail={"payment_id": pid})
            results.append({"id": pid, "status": "duplicate", "reason": None})
            continue

        seen.add(pid)

        reason = None
        if src not in accounts or dst not in accounts:
            reason = "no_account"
        elif amount > 1000:
            reason = "limit"
        elif accounts[src] < amount:
            reason = "funds"

        if reason is not None:
            emit("M-APP", "APP.PAYMENT.REJECTED", "c-1", level="INFO",
                 req=["REQ-0002", "REQ-0003", "REQ-0004", "REQ-0005"],
                 detail={"payment_id": pid, "reason": reason, "amount": amount})
            results.append({"id": pid, "status": "rejected", "reason": reason})
            continue

        accounts[src] -= amount
        accounts[dst] += amount

        emit("M-APP", "APP.PAYMENT.ACCEPTED", "c-1", level="INFO",
             req=["REQ-0003", "REQ-0004"],
             detail={"payment_id": pid, "amount": amount})
        emit("M-APP", "APP.BALANCE.CHANGE", "c-1", level="INFO",
             req=["REQ-0001", "REQ-0005"],
             detail={"payment_id": pid, "account": src, "delta": -amount})
        emit("M-APP", "APP.BALANCE.CHANGE", "c-1", level="INFO",
             req=["REQ-0001", "REQ-0005"],
             detail={"payment_id": pid, "account": dst, "delta": amount})
        emit("M-APP", "APP.BALANCE.SNAPSHOT", "c-1", level="INFO",
             req=["REQ-0004"],
             detail={"account": src, "balance": accounts[src]})
        emit("M-APP", "APP.BALANCE.SNAPSHOT", "c-1", level="INFO",
             req=["REQ-0004"],
             detail={"account": dst, "balance": accounts[dst]})

        results.append({"id": pid, "status": "done", "reason": None})

    return {"balances": accounts, "results": results}
>>>

<<<FILE scenario.json
[
  {
    "accounts": {"A": 100.0, "B": 0, "C": 2000.0, "D": 0},
    "payments": [
      {"id": "p1", "from": "A", "to": "B", "amount": 10.5},
      {"id": "p2", "from": "A", "to": "B", "amount": 10.5},
      {"id": "p3", "from": "B", "to": "A", "amount": 500.0},
      {"id": "p3", "from": "B", "to": "A", "amount": 500.0},
      {"id": "p4", "from": "X", "to": "A", "amount": 5.0},
      {"id": "p5", "from": "B", "to": "Y", "amount": 5.0},
      {"id": "p6", "from": "A", "to": "B", "amount": 1500.0},
      {"id": "p7", "from": "C", "to": "D", "amount": 1000.0},
      {"id": "p8", "from": "B", "to": "A", "amount": 500.0},
      {"id": "p9", "from": "A", "to": "B", "amount": 89.5}
    ]
  }
]
>>>

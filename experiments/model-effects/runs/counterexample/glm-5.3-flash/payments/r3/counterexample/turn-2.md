<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 4294, "completion_tokens": 1482, "total_tokens": 5776, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 253}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0013851, "allowance": 0.0013851, "tokens": {"input": 4294, "output": 1482, "reasoning": 253, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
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
    "name": "dup-after-done",
    "data": {
      "accounts": {"A": 100.0, "B": 0},
      "payments": [
        {"id": "p1", "from": "A", "to": "B", "amount": 10.5},
        {"id": "dup1", "from": "A", "to": "B", "amount": 10.5},
        {"id": "dup1", "from": "A", "to": "B", "amount": 10.5}
      ]
    }
  },
  {
    "name": "dup-after-rejected",
    "data": {
      "accounts": {"A": 5.0, "B": 0},
      "payments": [
        {"id": "p1", "from": "A", "to": "B", "amount": 10.0},
        {"id": "p1", "from": "A", "to": "B", "amount": 10.0}
      ]
    }
  },
  {
    "name": "no-account-from",
    "data": {
      "accounts": {"A": 100.0, "B": 0},
      "payments": [
        {"id": "p1", "from": "X", "to": "B", "amount": 10.0}
      ]
    }
  },
  {
    "name": "no-account-to",
    "data": {
      "accounts": {"A": 100.0, "B": 0},
      "payments": [
        {"id": "p1", "from": "A", "to": "X", "amount": 10.0}
      ]
    }
  },
  {
    "name": "limit-boundary",
    "data": {
      "accounts": {"A": 2000.0, "B": 0},
      "payments": [
        {"id": "p1", "from": "A", "to": "B", "amount": 1000},
        {"id": "p2", "from": "A", "to": "B", "amount": 1500}
      ]
    }
  },
  {
    "name": "funds-boundary",
    "data": {
      "accounts": {"A": 100.0, "B": 0},
      "payments": [
        {"id": "p1", "from": "A", "to": "B", "amount": 100.0}
      ]
    }
  },
  {
    "name": "not-enough-funds",
    "data": {
      "accounts": {"A": 50.0, "B": 0},
      "payments": [
        {"id": "p1", "from": "A", "to": "B", "amount": 100.0}
      ]
    }
  },
  {
    "name": "rejected-no-balance-change",
    "data": {
      "accounts": {"A": 50.0, "B": 0},
      "payments": [
        {"id": "p1", "from": "A", "to": "B", "amount": 100.0},
        {"id": "p2", "from": "A", "to": "X", "amount": 10.0}
      ]
    }
  }
]
>>>

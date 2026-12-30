<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 2594, "completion_tokens": 1483, "total_tokens": 4077, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 118}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0011306, "allowance": 0.0011306, "tokens": {"input": 2594, "output": 1483, "reasoning": 118, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
import src.log as log


def solve(data: dict) -> dict:
    balances = dict(data.get("accounts", {}))
    seen_ids = set()
    results = []

    for payment in data.get("payments", []):
        pid = payment.get("id")
        src = payment.get("from")
        dst = payment.get("to")
        amount = payment.get("amount")
        attempt = len(seen_ids) + 1

        if pid in seen_ids:
            log.emit("M-APP", "APP.PAYMENT.DUPLICATE", "c-1", level="INFO",
                     req=["REQ-0001"],
                     detail={"id": pid, "from": src, "to": dst,
                             "amount": amount, "payment_status": "duplicate"})
            results.append({"id": pid, "status": "duplicate", "reason": None})
            continue

        seen_ids.add(pid)

        if src not in balances or dst not in balances:
            log.emit("M-APP", "APP.PAYMENT.REJECTED", "c-1", level="INFO",
                     req=["REQ-0002"],
                     detail={"id": pid, "from": src, "to": dst,
                             "amount": amount, "reason": "no_account",
                             "payment_id": pid, "payment_status": "rejected"})
            results.append({"id": pid, "status": "rejected", "reason": "no_account"})
            continue

        if amount > 1000:
            log.emit("M-APP", "APP.PAYMENT.REJECTED", "c-1", level="INFO",
                     req=["REQ-0003"],
                     detail={"id": pid, "from": src, "to": dst,
                             "amount": amount, "reason": "limit",
                             "payment_id": pid, "payment_status": "rejected"})
            results.append({"id": pid, "status": "rejected", "reason": "limit"})
            continue

        if balances[src] < amount:
            log.emit("M-APP", "APP.PAYMENT.REJECTED", "c-1", level="INFO",
                     req=["REQ-0004"],
                     detail={"id": pid, "from": src, "to": dst,
                             "amount": amount, "reason": "funds",
                             "payment_id": pid, "payment_status": "rejected"})
            results.append({"id": pid, "status": "rejected", "reason": "funds"})
            continue

        balances[src] -= amount
        balances[dst] += amount
        log.emit("M-APP", "APP.PAYMENT.DONE", "c-1", level="INFO",
                 req=["REQ-0004"],
                 detail={"id": pid, "from": src, "to": dst,
                         "amount": amount, "payment_status": "done"})
        log.emit("M-APP", "APP.BALANCE.CHANGE", "c-1", level="INFO",
                 req=["REQ-0005"],
                 detail={"id": pid, "payment_id": pid, "account": src,
                         "amount": amount, "balance_after": balances[src],
                         "payment_status": "done"})
        log.emit("M-APP", "APP.BALANCE.CHANGE", "c-1", level="INFO",
                 req=["REQ-0005"],
                 detail={"id": pid, "payment_id": pid, "account": dst,
                         "amount": amount, "balance_after": balances[dst],
                         "payment_status": "done"})
        results.append({"id": pid, "status": "done", "reason": None})

    return {"balances": balances, "results": results}
>>>

<<<FILE scenario.json
[
  {
    "name": "basic_transfer",
    "input": {
      "accounts": {"A": 100.0, "B": 0},
      "payments": [
        {"id": "p1", "from": "A", "to": "B", "amount": 10.5}
      ]
    }
  },
  {
    "name": "duplicate_of_done",
    "input": {
      "accounts": {"A": 100.0, "B": 0},
      "payments": [
        {"id": "p1", "from": "A", "to": "B", "amount": 10.5},
        {"id": "p1", "from": "A", "to": "B", "amount": 10.5}
      ]
    }
  },
  {
    "name": "duplicate_of_rejected",
    "input": {
      "accounts": {"A": 100.0},
      "payments": [
        {"id": "p1", "from": "A", "to": "X", "amount": 5.0},
        {"id": "p1", "from": "A", "to": "B", "amount": 5.0}
      ]
    }
  },
  {
    "name": "no_account",
    "input": {
      "accounts": {"A": 100.0, "B": 50.0},
      "payments": [
        {"id": "r1", "from": "X", "to": "B", "amount": 5.0},
        {"id": "r2", "from": "A", "to": "X", "amount": 5.0}
      ]
    }
  },
  {
    "name": "limit",
    "input": {
      "accounts": {"A": 2000.0, "B": 0},
      "payments": [
        {"id": "l1", "from": "A", "to": "B", "amount": 1000},
        {"id": "l2", "from": "A", "to": "B", "amount": 1000.01}
      ]
    }
  },
  {
    "name": "funds_and_zeroing",
    "input": {
      "accounts": {"A": 30.0, "B": 0},
      "payments": [
        {"id": "z1", "from": "A", "to": "B", "amount": 30.0},
        {"id": "f1", "from": "A", "to": "B", "amount": 1.0}
      ]
    }
  }
]
>>>

<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 3607, "completion_tokens": 1597, "total_tokens": 5204, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 368}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00133955, "allowance": 0.00133955, "tokens": {"input": 3607, "output": 1597, "reasoning": 368, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
import src.log

LIMIT = 1000.0


def solve(data: dict) -> dict:
    balances = {k: float(v) for k, v in data["accounts"].items()}
    seen = set()
    results = []

    for attempt, payment in enumerate(data["payments"], start=1):
        pid = payment["id"]
        src = payment["from"]
        dst = payment["to"]
        amount = float(payment["amount"])

        if pid in seen:
            emit_duplicate(pid, attempt, amount)
            results.append({"id": pid, "status": "duplicate", "reason": None})
            continue

        seen.add(pid)

        if src not in balances or dst not in balances:
            emit_rejected(pid, attempt, amount, "no_account", src, dst)
            results.append({"id": pid, "status": "rejected", "reason": "no_account"})
            continue

        if amount > LIMIT:
            emit_rejected(pid, attempt, amount, "limit", src, dst)
            results.append({"id": pid, "status": "rejected", "reason": "limit"})
            continue

        if balances[src] < amount:
            emit_rejected(pid, attempt, amount, "funds", src, dst)
            results.append({"id": pid, "status": "rejected", "reason": "funds"})
            continue

        balances[src] -= amount
        balances[dst] += amount

        src.log.emit("M-APP", "APP.PAYMENT.APPLIED", "c-1", level="INFO",
                     req=["REQ-0001", "REQ-0003", "REQ-0004"],
                     detail={"id": pid, "attempt": attempt, "amount": amount,
                             "from": src, "to": dst})
        src.log.emit("M-APP", "APP.BALANCE", "c-1", level="INFO",
                     req=["REQ-0004", "REQ-0005"],
                     detail={"account": src, "balance": balances[src]})
        src.log.emit("M-APP", "APP.BALANCE", "c-1", level="INFO",
                     req=["REQ-0004", "REQ-0005"],
                     detail={"account": dst, "balance": balances[dst]})

        results.append({"id": pid, "status": "done", "reason": None})

    return {"balances": balances, "results": results}


def emit_duplicate(pid: str, attempt: int, amount: float) -> None:
    src.log.emit("M-APP", "APP.PAYMENT.DUPLICATE", "c-1", level="INFO",
                 req=["REQ-0001"],
                 detail={"id": pid, "attempt": attempt, "amount": amount})


def emit_rejected(pid: str, attempt: int, amount: float, reason: str,
                  src: str, dst: str) -> None:
    src.log.emit("M-APP", "APP.PAYMENT.REJECTED", "c-1", level="INFO",
                 req=["REQ-0002", "REQ-0003", "REQ-0004", "REQ-0005"],
                 detail={"id": pid, "attempt": attempt, "amount": amount,
                         "reason": reason, "from": src, "to": dst})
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
    "accounts": {"A": 10.0, "B": 0},
    "payments": [
      {"id": "p1", "from": "A", "to": "B", "amount": 50.0},
      {"id": "p1", "from": "A", "to": "B", "amount": 50.0}
    ]
  },
  {
    "accounts": {"A": 100.0, "B": 0},
    "payments": [
      {"id": "pX", "from": "UNKNOWN", "to": "B", "amount": 10.5}
    ]
  },
  {
    "accounts": {"A": 100.0, "B": 0},
    "payments": [
      {"id": "pY", "from": "A", "to": "UNKNOWN", "amount": 10.5}
    ]
  },
  {
    "accounts": {"A": 2000.0, "B": 0},
    "payments": [
      {"id": "pL", "from": "A", "to": "B", "amount": 1000.01},
      {"id": "pE", "from": "A", "to": "B", "amount": 1000.0}
    ]
  },
  {
    "accounts": {"A": 100.0, "B": 0},
    "payments": [
      {"id": "pF", "from": "A", "to": "B", "amount": 150.0},
      {"id": "pZ", "from": "A", "to": "B", "amount": 100.0}
    ]
  },
  {
    "accounts": {"A": 100.0, "B": 0},
    "payments": [
      {"id": "pR", "from": "A", "to": "B", "amount": 150.0}
    ]
  }
]
>>>

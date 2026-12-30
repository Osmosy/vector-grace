<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 3397, "completion_tokens": 1996, "total_tokens": 5393, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 1038}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00150755, "allowance": 0.00150755, "tokens": {"input": 3397, "output": 1996, "reasoning": 1038, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from src.log import emit


def solve(data: dict) -> dict:
    accounts = dict(data.get("accounts", {}))
    payments = data.get("payments", [])
    seen = set()
    attempt = {}
    results = []

    for p in payments:
        pid = p["id"]
        attempt[pid] = attempt.get(pid, 0) + 1
        att = attempt[pid]

        if pid in seen:
            emit("M-APP", "APP.PAYMENT.DUPLICATE", "c-1", level="INFO",
                 req=["REQ-0001"], detail={"id": pid, "attempt": att})
            results.append({"id": pid, "status": "duplicate", "reason": None})
            continue

        seen.add(pid)
        frm = p.get("from")
        to = p.get("to")
        amount = p.get("amount")

        reason = None
        if frm not in accounts or to not in accounts:
            reason = "no_account"
        elif amount > 1000:
            reason = "limit"
        elif accounts[frm] < amount:
            reason = "funds"

        if reason is not None:
            emit("M-APP", "APP.PAYMENT.REJECTED", "c-1", level="INFO",
                 req=["REQ-0002", "REQ-0003", "REQ-0004", "REQ-0005"],
                 detail={"id": pid, "attempt": att, "reason": reason,
                         "amount": amount, "from": frm, "to": to})
            results.append({"id": pid, "status": "rejected", "reason": reason})
            continue

        emit("M-APP", "APP.PAYMENT.ACCEPTED", "c-1", level="INFO",
             req=["REQ-0003", "REQ-0004"],
             detail={"id": pid, "attempt": att, "amount": amount,
                     "from": frm, "to": to})

        accounts[frm] = round(accounts[frm] - amount, 10)
        accounts[to] = round(accounts[to] + amount, 10)

        emit("M-APP", "APP.BALANCE.CHANGE", "c-1", level="INFO",
             req=["REQ-0001", "REQ-0004", "REQ-0005"],
             detail={"payment_id": pid, "attempt": att, "account": frm,
                     "delta": -amount, "balance_after": accounts[frm]})
        emit("M-APP", "APP.BALANCE.CHANGE", "c-1", level="INFO",
             req=["REQ-0001", "REQ-0004", "REQ-0005"],
             detail={"payment_id": pid, "attempt": att, "account": to,
                     "delta": amount, "balance_after": accounts[to]})

        results.append({"id": pid, "status": "done", "reason": None})

    return {"balances": accounts, "results": results}
>>>

<<<FILE scenario.json
[
  {
    "accounts": {"A": 100.0, "B": 0.0, "C": 50.0, "D": 2000.0},
    "payments": [
      {"id": "p1", "from": "A", "to": "B", "amount": 10.5},
      {"id": "p1", "from": "A", "to": "B", "amount": 10.5},
      {"id": "pX", "from": "A", "to": "GHOST", "amount": 10.0},
      {"id": "pBIG", "from": "A", "to": "B", "amount": 1500.0},
      {"id": "pMAX", "from": "D", "to": "A", "amount": 1000.0},
      {"id": "pPOOR", "from": "B", "to": "A", "amount": 500.0},
      {"id": "pBAD", "from": "B", "to": "A", "amount": 20.0},
      {"id": "pGOOD", "from": "B", "to": "A", "amount": 5.0},
      {"id": "pEXACT", "from": "C", "to": "B", "amount": 50.0}
    ]
  }
]
>>>

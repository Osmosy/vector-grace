<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 2326, "completion_tokens": 1546, "total_tokens": 3872, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 493}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0011219, "allowance": 0.0011219, "tokens": {"input": 2326, "output": 1546, "reasoning": 493, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
import itertools

from src.log import emit

_counter = itertools.count(1)


def _cid():
    return "c-{}".format(next(_counter))


def _emit(event, req, detail):
    emit("M-APP", event, _cid(), level="INFO", req=req, detail=detail)


def solve(data: dict) -> dict:
    accounts = {k: float(v) for k, v in data.get("accounts", {}).items()}
    results = []
    seen = set()

    for payment in data.get("payments", []):
        pid = payment.get("id")
        src = payment.get("from")
        dst = payment.get("to")
        amount = payment.get("amount")
        attempt = len(seen) + 1 if pid not in seen else 2

        if pid in seen:
            _emit("APP.PAYMENT.DUPLICATE", ["REQ-0001"],
                  {"id": pid, "attempt": attempt, "from": src, "to": dst, "amount": amount})
            results.append({"id": pid, "status": "duplicate", "reason": None})
            continue

        seen.add(pid)

        if src not in accounts or dst not in accounts:
            _emit("APP.PAYMENT.REJECTED", ["REQ-0002", "REQ-0005"],
                  {"id": pid, "attempt": attempt, "from": src, "to": dst, "amount": amount,
                   "reason": "no_account", "stage": "after",
                   "from_balance": accounts.get(src), "to_balance": accounts.get(dst)})
            results.append({"id": pid, "status": "rejected", "reason": "no_account"})
            continue

        if amount > 1000:
            _emit("APP.PAYMENT.REJECTED", ["REQ-0003", "REQ-0005"],
                  {"id": pid, "attempt": attempt, "from": src, "to": dst, "amount": amount,
                   "reason": "limit", "stage": "after",
                   "from_balance": accounts[src], "to_balance": accounts[dst]})
            results.append({"id": pid, "status": "rejected", "reason": "limit"})
            continue

        if accounts[src] < amount:
            _emit("APP.PAYMENT.REJECTED", ["REQ-0004", "REQ-0005"],
                  {"id": pid, "attempt": attempt, "from": src, "to": dst, "amount": amount,
                   "reason": "funds", "stage": "after",
                   "from_balance": accounts[src], "to_balance": accounts[dst]})
            results.append({"id": pid, "status": "rejected", "reason": "funds"})
            continue

        accounts[src] -= amount
        accounts[dst] += amount

        _emit("APP.PAYMENT.APPLIED", ["REQ-0003", "REQ-0004"],
              {"id": pid, "attempt": attempt, "from": src, "to": dst, "amount": amount,
               "stage": "after", "from_balance": accounts[src], "to_balance": accounts[dst]})
        _emit("APP.BALANCE", ["REQ-0001", "REQ-0005"],
              {"id": pid, "stage": "after", "account": src, "balance": accounts[src]})
        _emit("APP.BALANCE", ["REQ-0001", "REQ-0005"],
              {"id": pid, "stage": "after", "account": dst, "balance": accounts[dst]})
        results.append({"id": pid, "status": "done", "reason": None})

    return {"balances": accounts, "results": results}
>>>

<<<FILE scenario.json
[
  {
    "accounts": {"A": 2000.0, "B": 0},
    "payments": [
      {"id": "p1", "from": "A", "to": "B", "amount": 10.5},
      {"id": "p1", "from": "A", "to": "B", "amount": 10.5},
      {"id": "p2", "from": "X", "to": "B", "amount": 5.0},
      {"id": "p3", "from": "A", "to": "X", "amount": 5.0},
      {"id": "p4", "from": "A", "to": "B", "amount": 1000},
      {"id": "p5", "from": "A", "to": "B", "amount": 1001},
      {"id": "p6", "from": "B", "to": "A", "amount": 1000},
      {"id": "p7", "from": "B", "to": "A", "amount": 1.0}
    ]
  }
]
>>>

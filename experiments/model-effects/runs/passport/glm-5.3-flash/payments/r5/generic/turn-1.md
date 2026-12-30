<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 485, "completion_tokens": 630, "total_tokens": 1115, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00038775, "allowance": 0.00038775, "tokens": {"input": 485, "output": 630, "reasoning": 0, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
def solve(data: dict) -> dict:
    accounts = {k: float(v) for k, v in data.get("accounts", {}).items()}
    seen = set()
    results = []

    for payment in data.get("payments", []):
        pid = payment.get("id")
        src = payment.get("from")
        dst = payment.get("to")
        amount = payment.get("amount")

        if pid in seen:
            results.append({"id": pid, "status": "duplicate", "reason": None})
            continue
        seen.add(pid)

        if src not in accounts or dst not in accounts:
            results.append({"id": pid, "status": "rejected", "reason": "no_account"})
            continue

        if amount is None or not isinstance(amount, (int, float)) or amount > 1000:
            results.append({"id": pid, "status": "rejected", "reason": "limit"})
            continue

        if accounts[src] < amount:
            results.append({"id": pid, "status": "rejected", "reason": "funds"})
            continue

        accounts[src] -= amount
        accounts[dst] += amount
        results.append({"id": pid, "status": "done", "reason": None})

    return {"balances": accounts, "results": results}
>>>
```<<<FILE src/app.py
def solve(data: dict) -> dict:
    balances = {k: float(v) for k, v in data.get("accounts", {}).items()}
    seen_ids = set()
    results = []

    for payment in data.get("payments", []):
        pid = payment.get("id")

        # REQ-0001: повтор по id не меняет остатки и не проверяется дальше
        if pid in seen_ids:
            results.append({"id": pid, "status": "duplicate", "reason": None})
            continue
        seen_ids.add(pid)

        src = payment.get("from")
        dst = payment.get("to")
        amount = payment.get("amount", 0)

        # REQ-0002
        if src not in balances or dst not in balances:
            results.append({"id": pid, "status": "rejected", "reason": "no_account"})
            continue

        # REQ-0003: не больше 1000, ровно 1000 можно
        if amount > 1000:
            results.append({"id": pid, "status": "rejected", "reason": "limit"})
            continue

        # REQ-0004: денег должно хватать, списать до нуля можно
        if balances[src] < amount:
            results.append({"id": pid, "status": "rejected", "reason": "funds"})
            continue

        balances[src] -= amount
        balances[dst] += amount
        results.append({"id": pid, "status": "done", "reason": None})

    return {"balances": balances, "results": results}
>>>
```

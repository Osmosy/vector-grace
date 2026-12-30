<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 485, "completion_tokens": 273, "total_tokens": 758, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00020925, "allowance": 0.00020925, "tokens": {"input": 485, "output": 273, "reasoning": 0, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
```python
<<<FILE src/app.py
def solve(data: dict) -> dict:
    accounts = dict(data.get("accounts", {}))
    payments = data.get("payments", [])

    balances = {k: float(v) for k, v in accounts.items()}
    seen_ids = set()
    results = []

    for payment in payments:
        pid = payment.get("id")
        src = payment.get("from")
        dst = payment.get("to")
        amount = payment.get("amount", 0)

        if pid in seen_ids:
            results.append({"id": pid, "status": "duplicate", "reason": None})
            continue

        reason = None
        if src not in balances or dst not in balances:
            reason = "no_account"
        elif amount > 1000:
            reason = "limit"
        elif balances[src] < amount:
            reason = "funds"

        if reason is None:
            balances[src] -= amount
            balances[dst] += amount
            results.append({"id": pid, "status": "done", "reason": None})
        else:
            results.append({"id": pid, "status": "rejected", "reason": reason})

        seen_ids.add(pid)

    return {"balances": balances, "results": results}
>>>
```

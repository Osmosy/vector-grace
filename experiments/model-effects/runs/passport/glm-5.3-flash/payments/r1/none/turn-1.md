<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 457, "completion_tokens": 264, "total_tokens": 721, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00020055, "allowance": 0.00020055, "tokens": {"input": 457, "output": 264, "reasoning": 0, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
```python
# src/app.py
def solve(data: dict) -> dict:
    balances = dict(data.get("accounts", {}))
    results = []
    seen = set()
    for p in data.get("payments", []):
        pid = p.get("id")
        if pid in seen:
            results.append({"id": pid, "status": "duplicate", "reason": None})
            continue
        seen.add(pid)
        src = p.get("from")
        dst = p.get("to")
        amount = p.get("amount", 0)
        if src not in balances or dst not in balances:
            results.append({"id": pid, "status": "rejected", "reason": "no_account"})
            continue
        if amount > 1000:
            results.append({"id": pid, "status": "rejected", "reason": "limit"})
            continue
        if balances[src] < amount:
            results.append({"id": pid, "status": "rejected", "reason": "funds"})
            continue
        balances[src] -= amount
        balances[dst] += amount
        results.append({"id": pid, "status": "done", "reason": None})
    return {"balances": balances, "results": results}
```

<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 457, "completion_tokens": 287, "total_tokens": 744, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00021205, "allowance": 0.00021205, "tokens": {"input": 457, "output": 287, "reasoning": 0, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
```python
# src/app.py
from typing import Any


def solve(data: dict) -> dict:
    balances: dict[str, float] = dict(data.get("accounts", {}))
    results: list[dict[str, Any]] = []
    seen_ids: set[str] = set()

    for payment in data.get("payments", []):
        pid = payment.get("id")
        src = payment.get("from")
        dst = payment.get("to")
        amount = payment.get("amount")

        if pid in seen_ids:
            results.append({"id": pid, "status": "duplicate", "reason": None})
            continue
        seen_ids.add(pid)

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

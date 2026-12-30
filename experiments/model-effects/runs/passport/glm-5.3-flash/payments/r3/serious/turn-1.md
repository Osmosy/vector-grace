<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 562, "completion_tokens": 257, "total_tokens": 819, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 2}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0002128, "allowance": 0.0002128, "tokens": {"input": 562, "output": 257, "reasoning": 2, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from typing import Optional


def solve(data: dict) -> dict:
    balances = dict(data.get("accounts", {}))
    seen_ids = set()
    results = []

    for payment in data.get("payments", []):
        pid = payment.get("id")
        src = payment.get("from")
        dst = payment.get("to")
        amount = payment.get("amount")

        if pid in seen_ids:
            results.append({"id": pid, "status": "duplicate", "reason": None})
            continue
        seen_ids.add(pid)

        reason: Optional[str] = None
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

    return {"balances": balances, "results": results}
>>>
```

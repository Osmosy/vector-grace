<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 562, "completion_tokens": 395, "total_tokens": 957, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0002818, "allowance": 0.0002818, "tokens": {"input": 562, "output": 395, "reasoning": 0, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from typing import Any, Dict, List, Optional


LIMIT = 1000.0


def solve(data: Dict[str, Any]) -> Dict[str, Any]:
    accounts: Dict[str, float] = dict(data.get("accounts", {}))
    payments: List[Dict[str, Any]] = list(data.get("payments", []))

    balances: Dict[str, float] = {k: float(v) for k, v in accounts.items()}
    seen_ids: set = set()
    results: List[Dict[str, Any]] = []

    for payment in payments:
        pid: Optional[str] = payment.get("id")
        src: Optional[str] = payment.get("from")
        dst: Optional[str] = payment.get("to")
        amount = payment.get("amount")

        if pid in seen_ids:
            results.append({"id": pid, "status": "duplicate", "reason": None})
            continue

        seen_ids.add(pid)

        if (
            src not in balances
            or dst not in balances
            or not isinstance(src, str)
            or not isinstance(dst, str)
        ):
            results.append({"id": pid, "status": "rejected", "reason": "no_account"})
            continue

        if amount is None or float(amount) > LIMIT:
            results.append({"id": pid, "status": "rejected", "reason": "limit"})
            continue

        amount = float(amount)

        if balances[src] < amount:
            results.append({"id": pid, "status": "rejected", "reason": "funds"})
            continue

        balances[src] = balances[src] - amount
        balances[dst] = balances[dst] + amount
        results.append({"id": pid, "status": "done", "reason": None})

    return {"balances": balances, "results": results}
>>>
```

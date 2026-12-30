<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 562, "completion_tokens": 270, "total_tokens": 832, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 2}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0002193, "allowance": 0.0002193, "tokens": {"input": 562, "output": 270, "reasoning": 2, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
def solve(data: dict) -> dict:
    balances = {k: v for k, v in data.get("accounts", {}).items()}
    seen = set()
    results = []
    for payment in data.get("payments", []):
        pid = payment.get("id")
        if pid in seen:
            results.append({"id": pid, "status": "duplicate", "reason": None})
            continue
        seen.add(pid)
        src = payment.get("from")
        dst = payment.get("to")
        amount = payment.get("amount")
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
>>>

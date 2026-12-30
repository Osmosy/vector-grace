<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 457, "completion_tokens": 262, "total_tokens": 719, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00019955, "allowance": 0.00019955, "tokens": {"input": 457, "output": 262, "reasoning": 0, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
def solve(data: dict) -> dict:
    accounts = dict(data.get("accounts", {}))
    seen_ids = set()
    results = []
    for payment in data.get("payments", []):
        pid = payment.get("id")
        if pid in seen_ids:
            results.append({"id": pid, "status": "duplicate", "reason": None})
            continue
        seen_ids.add(pid)
        src = payment.get("from")
        dst = payment.get("to")
        amount = payment.get("amount")
        if src not in accounts or dst not in accounts:
            results.append({"id": pid, "status": "rejected", "reason": "no_account"})
            continue
        if amount > 1000:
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

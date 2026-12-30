<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 546, "completion_tokens": 247, "total_tokens": 793, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0002054, "allowance": 0.0002054, "tokens": {"input": 546, "output": 247, "reasoning": 0, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
def solve(data: dict) -> dict:
    balances = dict(data.get("accounts", {}))
    results = []
    seen = set()
    for p in data.get("payments", []):
        pid = p["id"]
        if pid in seen:
            results.append({"id": pid, "status": "duplicate", "reason": None})
            continue
        seen.add(pid)
        src, dst, amount = p["from"], p["to"], p["amount"]
        if src not in balances or dst not in balances:
            results.append({"id": pid, "status": "rejected", "reason": "no_account"})
        elif amount > 1000:
            results.append({"id": pid, "status": "rejected", "reason": "limit"})
        elif balances[src] < amount:
            results.append({"id": pid, "status": "rejected", "reason": "funds"})
        else:
            balances[src] -= amount
            balances[dst] += amount
            results.append({"id": pid, "status": "done", "reason": None})
    return {"balances": balances, "results": results}
>>>

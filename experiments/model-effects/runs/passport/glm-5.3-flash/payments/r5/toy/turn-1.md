<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 546, "completion_tokens": 251, "total_tokens": 797, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0002074, "allowance": 0.0002074, "tokens": {"input": 546, "output": 251, "reasoning": 0, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
def solve(data: dict) -> dict:
    accounts = {k: float(v) for k, v in data.get("accounts", {}).items()}
    results = []
    seen = set()
    for p in data.get("payments", []):
        pid = p.get("id")
        if pid in seen:
            results.append({"id": pid, "status": "duplicate", "reason": None})
            continue
        seen.add(pid)
        src, dst, amount = p.get("from"), p.get("to"), p.get("amount")
        reason = None
        if src not in accounts or dst not in accounts:
            reason = "no_account"
        elif amount > 1000:
            reason = "limit"
        elif accounts[src] < amount:
            reason = "funds"
        if reason is not None:
            results.append({"id": pid, "status": "rejected", "reason": reason})
        else:
            accounts[src] -= amount
            accounts[dst] += amount
            results.append({"id": pid, "status": "done", "reason": None})
    return {"balances": accounts, "results": results}
>>>

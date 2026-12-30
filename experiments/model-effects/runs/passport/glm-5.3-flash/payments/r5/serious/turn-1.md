<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 562, "completion_tokens": 273, "total_tokens": 835, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0002208, "allowance": 0.0002208, "tokens": {"input": 562, "output": 273, "reasoning": 0, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
def solve(data: dict) -> dict:
    accounts = {k: float(v) for k, v in data.get("accounts", {}).items()}
    results = []
    seen_ids = set()

    for p in data.get("payments", []):
        pid = p.get("id")
        if pid in seen_ids:
            results.append({"id": pid, "status": "duplicate", "reason": None})
            continue
        seen_ids.add(pid)

        src = p.get("from")
        dst = p.get("to")
        amount = p.get("amount")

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

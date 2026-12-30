<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 485, "completion_tokens": 307, "total_tokens": 792, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 2}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00022625, "allowance": 0.00022625, "tokens": {"input": 485, "output": 307, "reasoning": 2, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
def solve(data: dict) -> dict:
    accounts = {k: float(v) for k, v in data.get("accounts", {}).items()}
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

        if (
            src not in accounts
            or dst not in accounts
            or not isinstance(amount, (int, float))
            or isinstance(amount, bool)
        ):
            results.append({"id": pid, "status": "rejected", "reason": "no_account"})
            continue

        amount = float(amount)

        if amount > 1000.0:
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

<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 503, "completion_tokens": 768, "total_tokens": 1271, "prompt_tokens_details": {"cached_tokens": 256}, "completion_tokens_details": {"reasoning_tokens": 451}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00049862, "allowance": 0.00029917, "tokens": {"input": 247, "output": 768, "reasoning": 451, "cache_read": 256, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
def solve(data: dict) -> dict:
    balances = dict(data.get("accounts", {}))
    seen_ids = set()
    results = []

    for payment in data.get("payments", []):
        payment_id = payment.get("id")

        if payment_id in seen_ids:
            results.append({
                "id": payment_id,
                "status": "duplicate",
                "reason": None
            })
            continue

        seen_ids.add(payment_id)

        source = payment.get("from")
        target = payment.get("to")
        amount = payment.get("amount", 0)

        if source not in balances or target not in balances:
            results.append({
                "id": payment_id,
                "status": "rejected",
                "reason": "no_account"
            })
            continue

        if amount > 1000:
            results.append({
                "id": payment_id,
                "status": "rejected",
                "reason": "limit"
            })
            continue

        if balances[source] < amount:
            results.append({
                "id": payment_id,
                "status": "rejected",
                "reason": "funds"
            })
            continue

        balances[source] -= amount
        balances[target] += amount

        results.append({
            "id": payment_id,
            "status": "done",
            "reason": None
        })

    return {
        "balances": balances,
        "results": results
    }
>>>


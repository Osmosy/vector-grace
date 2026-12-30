<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 602, "completion_tokens": 497, "total_tokens": 1099, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 0, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 212, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0003885, "allowance": 0.0002331, "tokens": {"input": 602, "output": 497, "reasoning": 212, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
def solve(data: dict) -> dict:
    accounts = dict(data.get("accounts", {}))
    payments = data.get("payments", [])
    seen_ids = set()
    results = []

    for payment in payments:
        payment_id = payment.get("id")

        if payment_id in seen_ids:
            results.append({
                "id": payment_id,
                "status": "duplicate",
                "reason": None,
            })
            continue

        seen_ids.add(payment_id)

        source = payment.get("from")
        target = payment.get("to")
        amount = payment.get("amount")

        reason = None

        if source not in accounts or target not in accounts:
            reason = "no_account"
        elif amount > 1000:
            reason = "limit"
        elif accounts[source] < amount:
            reason = "funds"

        if reason is not None:
            results.append({
                "id": payment_id,
                "status": "rejected",
                "reason": reason,
            })
            continue

        accounts[source] -= amount
        accounts[target] += amount

        results.append({
            "id": payment_id,
            "status": "done",
            "reason": None,
        })

    return {
        "balances": accounts,
        "results": results,
    }
>>>

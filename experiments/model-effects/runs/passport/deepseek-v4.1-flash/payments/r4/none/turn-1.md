<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 503, "completion_tokens": 851, "total_tokens": 1354, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 256, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 519, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00054842, "allowance": 0.00032905, "tokens": {"input": 247, "output": 851, "reasoning": 519, "cache_read": 256, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from decimal import Decimal


def solve(data: dict) -> dict:
    accounts = {
        name: Decimal(str(balance))
        for name, balance in data.get("accounts", {}).items()
    }

    results = []
    seen_ids = set()

    for payment in data.get("payments", []):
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
        destination = payment.get("to")
        amount = Decimal(str(payment.get("amount")))

        reason = None

        if source not in accounts or destination not in accounts:
            reason = "no_account"
        elif amount > Decimal("1000"):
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
        accounts[destination] += amount

        results.append({
            "id": payment_id,
            "status": "done",
            "reason": None,
        })

    balances = {
        name: float(balance)
        for name, balance in accounts.items()
    }

    return {
        "balances": balances,
        "results": results,
    }
>>>


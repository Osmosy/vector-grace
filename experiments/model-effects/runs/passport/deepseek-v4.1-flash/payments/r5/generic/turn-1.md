<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 532, "completion_tokens": 2610, "total_tokens": 3142, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 512, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 2217, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00157054, "allowance": 0.00094232, "tokens": {"input": 20, "output": 2610, "reasoning": 2217, "cache_read": 512, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from decimal import Decimal


LIMIT = Decimal("1000")


def _to_decimal(value) -> Decimal:
    return Decimal(str(value))


def solve(data: dict) -> dict:
    accounts = data.get("accounts") or {}
    payments = data.get("payments") or []

    balances = {
        account: _to_decimal(balance)
        for account, balance in accounts.items()
    }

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
        destination = payment.get("to")

        if source not in balances or destination not in balances:
            results.append({
                "id": payment_id,
                "status": "rejected",
                "reason": "no_account",
            })
            continue

        amount = _to_decimal(payment.get("amount"))

        if amount > LIMIT:
            results.append({
                "id": payment_id,
                "status": "rejected",
                "reason": "limit",
            })
            continue

        if balances[source] < amount:
            results.append({
                "id": payment_id,
                "status": "rejected",
                "reason": "funds",
            })
            continue

        balances[source] -= amount
        balances[destination] += amount

        results.append({
            "id": payment_id,
            "status": "done",
            "reason": None,
        })

    return {
        "balances": {
            account: float(balance)
            for account, balance in balances.items()
        },
        "results": results,
    }
>>>

<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 617, "completion_tokens": 1814, "total_tokens": 2431, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 0, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 1392, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00118095, "allowance": 0.00070857, "tokens": {"input": 617, "output": 1814, "reasoning": 1392, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from decimal import Decimal


def _to_decimal(value) -> Decimal:
    return Decimal(str(value))


def _to_number(value: Decimal):
    if value == value.to_integral_value():
        return int(value)
    return float(value)


def solve(data: dict) -> dict:
    account_values = data.get("accounts", {})
    balances = {
        account_id: _to_decimal(amount)
        for account_id, amount in account_values.items()
    }

    seen_ids = set()
    results = []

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
        amount = _to_decimal(payment.get("amount", 0))

        if source not in balances or destination not in balances:
            results.append({
                "id": payment_id,
                "status": "rejected",
                "reason": "no_account",
            })
            continue

        if amount > Decimal("1000"):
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
            account_id: _to_number(amount)
            for account_id, amount in balances.items()
        },
        "results": results,
    }
>>>


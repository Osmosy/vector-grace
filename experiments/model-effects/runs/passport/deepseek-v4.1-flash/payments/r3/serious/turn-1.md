<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 617, "completion_tokens": 2659, "total_tokens": 3276, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 0, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 2201, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00168795, "allowance": 0.00101277, "tokens": {"input": 617, "output": 2659, "reasoning": 2201, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from decimal import Decimal
from typing import Any


_LIMIT = Decimal("1000")


def _to_decimal(value: Any) -> Decimal:
    if isinstance(value, Decimal):
        return value
    return Decimal(str(value))


def _to_number(value: Decimal) -> int | float:
    if value == value.to_integral_value():
        return int(value)
    return float(value)


def solve(data: dict) -> dict:
    accounts = data.get("accounts", {})
    payments = data.get("payments", [])

    balances = {
        account_id: _to_decimal(balance)
        for account_id, balance in accounts.items()
    }

    seen_ids: set[Any] = set()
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

        from_account = payment.get("from")
        to_account = payment.get("to")
        amount = _to_decimal(payment.get("amount"))

        if from_account not in balances or to_account not in balances:
            results.append({
                "id": payment_id,
                "status": "rejected",
                "reason": "no_account",
            })
        elif amount > _LIMIT:
            results.append({
                "id": payment_id,
                "status": "rejected",
                "reason": "limit",
            })
        elif balances[from_account] < amount:
            results.append({
                "id": payment_id,
                "status": "rejected",
                "reason": "funds",
            })
        else:
            balances[from_account] -= amount
            balances[to_account] += amount
            results.append({
                "id": payment_id,
                "status": "done",
                "reason": None,
            })

    return {
        "balances": {
            account_id: _to_number(balance)
            for account_id, balance in balances.items()
        },
        "results": results,
    }
>>>

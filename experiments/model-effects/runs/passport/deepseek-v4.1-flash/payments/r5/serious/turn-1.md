<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 617, "completion_tokens": 3203, "total_tokens": 3820, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 2803}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00201435, "allowance": 0.00120861, "tokens": {"input": 617, "output": 3203, "reasoning": 2803, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from decimal import Decimal


def _to_decimal(value):
    if isinstance(value, Decimal):
        return value
    return Decimal(str(value))


def solve(data: dict) -> dict:
    accounts = data.get("accounts", {})
    payments = data.get("payments", [])

    balances = {
        account: _to_decimal(value)
        for account, value in accounts.items()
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

        from_account = payment.get("from")
        to_account = payment.get("to")

        if from_account not in balances or to_account not in balances:
            results.append({
                "id": payment_id,
                "status": "rejected",
                "reason": "no_account",
            })
            continue

        amount = _to_decimal(payment.get("amount"))

        if amount > Decimal("1000"):
            results.append({
                "id": payment_id,
                "status": "rejected",
                "reason": "limit",
            })
            continue

        if balances[from_account] < amount:
            results.append({
                "id": payment_id,
                "status": "rejected",
                "reason": "funds",
            })
            continue

        balances[from_account] -= amount
        balances[to_account] += amount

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

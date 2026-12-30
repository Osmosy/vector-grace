<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 532, "completion_tokens": 2698, "total_tokens": 3230, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 2279}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0016986, "allowance": 0.00101916, "tokens": {"input": 532, "output": 2698, "reasoning": 2279, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from decimal import Decimal


def _to_decimal(value) -> Decimal:
    if isinstance(value, Decimal):
        return value
    return Decimal(str(value))


def _to_output_number(value: Decimal):
    return float(value)


def solve(data: dict) -> dict:
    accounts = data.get("accounts") or {}
    payments = data.get("payments") or []

    balances = {
        account: _to_decimal(balance)
        for account, balance in accounts.items()
    }

    seen_ids = set()
    results = []
    limit = Decimal("1000")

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

        if source not in balances or target not in balances:
            results.append({
                "id": payment_id,
                "status": "rejected",
                "reason": "no_account",
            })
            continue

        amount = _to_decimal(payment["amount"])

        if amount > limit:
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
        balances[target] += amount

        results.append({
            "id": payment_id,
            "status": "done",
            "reason": None,
        })

    return {
        "balances": {
            account: _to_output_number(balance)
            for account, balance in balances.items()
        },
        "results": results,
    }
>>>

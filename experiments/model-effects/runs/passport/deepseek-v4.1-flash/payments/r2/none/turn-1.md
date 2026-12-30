<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 503, "completion_tokens": 1055, "total_tokens": 1558, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 677}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00070845, "allowance": 0.00042507, "tokens": {"input": 503, "output": 1055, "reasoning": 677, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from decimal import Decimal
from typing import Any


def solve(data: dict) -> dict:
    accounts = {
        name: Decimal(str(balance))
        for name, balance in data.get("accounts", {}).items()
    }
    results = []
    seen_ids = set()
    limit = Decimal("1000")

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

        from_account = payment.get("from")
        to_account = payment.get("to")
        amount = Decimal(str(payment.get("amount")))

        if from_account not in accounts or to_account not in accounts:
            results.append({
                "id": payment_id,
                "status": "rejected",
                "reason": "no_account",
            })
            continue

        if amount > limit:
            results.append({
                "id": payment_id,
                "status": "rejected",
                "reason": "limit",
            })
            continue

        if accounts[from_account] < amount:
            results.append({
                "id": payment_id,
                "status": "rejected",
                "reason": "funds",
            })
            continue

        accounts[from_account] -= amount
        accounts[to_account] += amount

        results.append({
            "id": payment_id,
            "status": "done",
            "reason": None,
        })

    balances = {name: float(balance) for name, balance in accounts.items()}

    return {
        "balances": balances,
        "results": results,
    }
>>>


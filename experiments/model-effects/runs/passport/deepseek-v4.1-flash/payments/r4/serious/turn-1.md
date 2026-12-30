<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 617, "completion_tokens": 2061, "total_tokens": 2678, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 1656}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00132915, "allowance": 0.00079749, "tokens": {"input": 617, "output": 2061, "reasoning": 1656, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from decimal import Decimal
from typing import Any


_LIMIT = Decimal("1000")


def _as_decimal(value: Any) -> Decimal:
    return Decimal(str(value))


def _as_number(value: Decimal) -> int | float:
    if value == value.to_integral_value():
        return int(value)
    return float(value)


def solve(data: dict) -> dict:
    """Process account payments in order and return final balances and results."""
    balances = {
        account: _as_decimal(amount)
        for account, amount in data["accounts"].items()
    }

    seen_ids: set[Any] = set()
    results: list[dict] = []

    for payment in data["payments"]:
        payment_id = payment["id"]

        if payment_id in seen_ids:
            results.append(
                {"id": payment_id, "status": "duplicate", "reason": None}
            )
            continue

        seen_ids.add(payment_id)

        source = payment["from"]
        destination = payment["to"]
        amount = _as_decimal(payment["amount"])

        reason = None

        if source not in balances or destination not in balances:
            reason = "no_account"
        elif amount > _LIMIT:
            reason = "limit"
        elif balances[source] < amount:
            reason = "funds"

        if reason is not None:
            results.append(
                {"id": payment_id, "status": "rejected", "reason": reason}
            )
            continue

        balances[source] -= amount
        balances[destination] += amount

        results.append(
            {"id": payment_id, "status": "done", "reason": None}
        )

    return {
        "balances": {
            account: _as_number(balance)
            for account, balance in balances.items()
        },
        "results": results,
    }
>>>

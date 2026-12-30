<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 532, "completion_tokens": 5143, "total_tokens": 5675, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 4559}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0031656, "allowance": 0.00189936, "tokens": {"input": 532, "output": 5143, "reasoning": 4559, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from decimal import Decimal


LIMIT = Decimal("1000")
_MISSING = object()


def _to_decimal(value) -> Decimal:
    if isinstance(value, Decimal):
        return value
    return Decimal(str(value))


def _register_identifier(identifier, seen_hashable, seen_unhashable) -> bool:
    """Возвращает True, если идентификатор уже встречался."""
    try:
        if identifier in seen_hashable:
            return True
        seen_hashable.add(identifier)
        return False
    except TypeError:
        # На случай экзотических нехешируемых идентификаторов.
        for previous in seen_unhashable:
            if identifier == previous:
                return True
        seen_unhashable.append(identifier)
        return False


def solve(data: dict) -> dict:
    raw_accounts = data.get("accounts") or {}
    balances = {
        account: _to_decimal(amount)
        for account, amount in raw_accounts.items()
    }

    payments = data.get("payments") or []
    results = []

    seen_hashable = set()
    seen_unhashable = []

    for payment in payments:
        payment_id = payment.get("id")

        if _register_identifier(payment_id, seen_hashable, seen_unhashable):
            results.append({
                "id": payment_id,
                "status": "duplicate",
                "reason": None,
            })
            continue

        from_account = payment.get("from", _MISSING)
        to_account = payment.get("to", _MISSING)

        if (
            from_account is _MISSING
            or to_account is _MISSING
            or from_account not in balances
            or to_account not in balances
        ):
            results.append({
                "id": payment_id,
                "status": "rejected",
                "reason": "no_account",
            })
            continue

        amount = _to_decimal(payment["amount"])

        if amount > LIMIT:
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
```

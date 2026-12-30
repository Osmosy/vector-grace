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

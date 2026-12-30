from decimal import Decimal


def _to_decimal(value):
    if isinstance(value, Decimal):
        return value
    return Decimal(str(value))


def _to_number(value: Decimal):
    if value == value.to_integral_value():
        return int(value)
    return float(value)


def solve(data: dict) -> dict:
    accounts = data.get("accounts", {})
    payments = data.get("payments", [])

    balances = {
        account: _to_decimal(amount)
        for account, amount in accounts.items()
    }

    limit = Decimal("1000")
    seen_ids = set()
    results = []

    for payment in payments:
        payment_id = payment["id"]

        if payment_id in seen_ids:
            results.append({
                "id": payment_id,
                "status": "duplicate",
                "reason": None,
            })
            continue

        seen_ids.add(payment_id)

        source = payment["from"]
        target = payment["to"]
        amount = _to_decimal(payment["amount"])

        if source not in balances or target not in balances:
            results.append({
                "id": payment_id,
                "status": "rejected",
                "reason": "no_account",
            })
        elif amount > limit:
            results.append({
                "id": payment_id,
                "status": "rejected",
                "reason": "limit",
            })
        elif balances[source] < amount:
            results.append({
                "id": payment_id,
                "status": "rejected",
                "reason": "funds",
            })
        else:
            balances[source] -= amount
            balances[target] += amount
            results.append({
                "id": payment_id,
                "status": "done",
                "reason": None,
            })

    return {
        "balances": {
            account: _to_number(amount)
            for account, amount in balances.items()
        },
        "results": results,
    }

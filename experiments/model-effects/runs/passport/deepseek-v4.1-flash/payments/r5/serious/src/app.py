# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи payments</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes></log-codes>
# </module-contract>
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

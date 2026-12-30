# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи payments</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes></log-codes>
# </module-contract>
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

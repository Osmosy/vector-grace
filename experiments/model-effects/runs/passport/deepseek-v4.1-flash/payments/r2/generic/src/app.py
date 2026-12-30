# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи payments</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes></log-codes>
# </module-contract>
from decimal import Decimal, InvalidOperation
from typing import Any


_MAX_PAYMENT = Decimal("1000")


def _to_decimal(value: Any) -> Decimal:
    if isinstance(value, Decimal):
        return value
    return Decimal(str(value))


def _to_output_number(value: Decimal) -> float:
    result = float(value)
    return 0.0 if result == 0.0 else result


def solve(data: dict) -> dict:
    accounts = data.get("accounts") or {}
    payments = data.get("payments") or []

    balances = {
        account: _to_decimal(amount)
        for account, amount in accounts.items()
    }

    seen_payment_ids = set()
    results = []

    for payment in payments:
        payment_id = payment.get("id")

        if payment_id in seen_payment_ids:
            results.append({
                "id": payment_id,
                "status": "duplicate",
                "reason": None,
            })
            continue

        seen_payment_ids.add(payment_id)

        source = payment.get("from")
        destination = payment.get("to")

        if source not in balances or destination not in balances:
            results.append({
                "id": payment_id,
                "status": "rejected",
                "reason": "no_account",
            })
            continue

        try:
            amount = _to_decimal(payment.get("amount"))
        except (InvalidOperation, ValueError, TypeError):
            amount = None

        if (
            amount is None
            or not amount.is_finite()
            or amount < Decimal("0")
            or amount > _MAX_PAYMENT
        ):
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
            account: _to_output_number(balance)
            for account, balance in balances.items()
        },
        "results": results,
    }

# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи payments</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes></log-codes>
# </module-contract>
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

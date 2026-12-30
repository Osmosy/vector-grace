from decimal import Decimal


def solve(data: dict) -> dict:
    accounts = {
        name: Decimal(str(balance))
        for name, balance in data.get("accounts", {}).items()
    }

    results = []
    seen_ids = set()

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
        amount = Decimal(str(payment.get("amount")))

        reason = None

        if source not in accounts or destination not in accounts:
            reason = "no_account"
        elif amount > Decimal("1000"):
            reason = "limit"
        elif accounts[source] < amount:
            reason = "funds"

        if reason is not None:
            results.append({
                "id": payment_id,
                "status": "rejected",
                "reason": reason,
            })
            continue

        accounts[source] -= amount
        accounts[destination] += amount

        results.append({
            "id": payment_id,
            "status": "done",
            "reason": None,
        })

    balances = {
        name: float(balance)
        for name, balance in accounts.items()
    }

    return {
        "balances": balances,
        "results": results,
    }

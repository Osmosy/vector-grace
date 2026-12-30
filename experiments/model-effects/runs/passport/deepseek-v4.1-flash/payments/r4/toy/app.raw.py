def solve(data: dict) -> dict:
    balances = dict(data.get("accounts", {}))
    payments = data.get("payments", [])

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
        amount = payment.get("amount", 0)

        reason = None

        if from_account not in balances or to_account not in balances:
            reason = "no_account"
        elif amount > 1000:
            reason = "limit"
        elif balances[from_account] < amount:
            reason = "funds"

        if reason is not None:
            results.append({
                "id": payment_id,
                "status": "rejected",
                "reason": reason,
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
        "balances": balances,
        "results": results,
    }

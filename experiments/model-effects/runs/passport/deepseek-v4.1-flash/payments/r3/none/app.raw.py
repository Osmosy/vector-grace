def solve(data: dict) -> dict:
    balances = dict(data.get("accounts", {}))
    seen_ids = set()
    results = []

    for payment in data.get("payments", []):
        payment_id = payment.get("id")

        if payment_id in seen_ids:
            results.append({
                "id": payment_id,
                "status": "duplicate",
                "reason": None
            })
            continue

        seen_ids.add(payment_id)

        source = payment.get("from")
        target = payment.get("to")
        amount = payment.get("amount", 0)

        if source not in balances or target not in balances:
            results.append({
                "id": payment_id,
                "status": "rejected",
                "reason": "no_account"
            })
            continue

        if amount > 1000:
            results.append({
                "id": payment_id,
                "status": "rejected",
                "reason": "limit"
            })
            continue

        if balances[source] < amount:
            results.append({
                "id": payment_id,
                "status": "rejected",
                "reason": "funds"
            })
            continue

        balances[source] -= amount
        balances[target] += amount

        results.append({
            "id": payment_id,
            "status": "done",
            "reason": None
        })

    return {
        "balances": balances,
        "results": results
    }

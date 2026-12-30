def solve(data: dict) -> dict:
    accounts = dict(data.get("accounts", {}))
    payments = data.get("payments", [])

    balances = {k: float(v) for k, v in accounts.items()}
    seen_ids = set()
    results = []

    for payment in payments:
        pid = payment.get("id")
        src = payment.get("from")
        dst = payment.get("to")
        amount = payment.get("amount", 0)

        if pid in seen_ids:
            results.append({"id": pid, "status": "duplicate", "reason": None})
            continue

        reason = None
        if src not in balances or dst not in balances:
            reason = "no_account"
        elif amount > 1000:
            reason = "limit"
        elif balances[src] < amount:
            reason = "funds"

        if reason is None:
            balances[src] -= amount
            balances[dst] += amount
            results.append({"id": pid, "status": "done", "reason": None})
        else:
            results.append({"id": pid, "status": "rejected", "reason": reason})

        seen_ids.add(pid)

    return {"balances": balances, "results": results}

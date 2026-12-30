def solve(data: dict) -> dict:
    balances = {k: v for k, v in data.get("accounts", {}).items()}
    seen_ids = set()
    results = []

    for payment in data.get("payments", []):
        pid = payment.get("id")
        src = payment.get("from")
        dst = payment.get("to")
        amount = payment.get("amount", 0)

        if pid in seen_ids:
            results.append({"id": pid, "status": "duplicate", "reason": None})
            continue

        if src not in balances or dst not in balances:
            seen_ids.add(pid)
            results.append({"id": pid, "status": "rejected", "reason": "no_account"})
            continue

        if amount > 1000:
            seen_ids.add(pid)
            results.append({"id": pid, "status": "rejected", "reason": "limit"})
            continue

        if balances[src] < amount:
            seen_ids.add(pid)
            results.append({"id": pid, "status": "rejected", "reason": "funds"})
            continue

        balances[src] -= amount
        balances[dst] += amount
        seen_ids.add(pid)
        results.append({"id": pid, "status": "done", "reason": None})

    return {"balances": balances, "results": results}

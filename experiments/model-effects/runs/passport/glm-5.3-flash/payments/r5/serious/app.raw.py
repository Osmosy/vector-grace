def solve(data: dict) -> dict:
    accounts = {k: float(v) for k, v in data.get("accounts", {}).items()}
    results = []
    seen_ids = set()

    for p in data.get("payments", []):
        pid = p.get("id")
        if pid in seen_ids:
            results.append({"id": pid, "status": "duplicate", "reason": None})
            continue
        seen_ids.add(pid)

        src = p.get("from")
        dst = p.get("to")
        amount = p.get("amount")

        if src not in accounts or dst not in accounts:
            results.append({"id": pid, "status": "rejected", "reason": "no_account"})
            continue

        if amount > 1000:
            results.append({"id": pid, "status": "rejected", "reason": "limit"})
            continue

        if accounts[src] < amount:
            results.append({"id": pid, "status": "rejected", "reason": "funds"})
            continue

        accounts[src] -= amount
        accounts[dst] += amount
        results.append({"id": pid, "status": "done", "reason": None})

    return {"balances": accounts, "results": results}

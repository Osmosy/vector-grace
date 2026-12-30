def solve(data: dict) -> dict:
    balances = dict(data.get("accounts", {}))
    results = []
    seen = set()
    for p in data.get("payments", []):
        pid = p.get("id")
        if pid in seen:
            results.append({"id": pid, "status": "duplicate", "reason": None})
            continue
        seen.add(pid)
        src, dst, amount = p.get("from"), p.get("to"), p.get("amount")
        if src not in balances or dst not in balances:
            results.append({"id": pid, "status": "rejected", "reason": "no_account"})
            continue
        if amount > 1000:
            results.append({"id": pid, "status": "rejected", "reason": "limit"})
            continue
        if balances[src] < amount:
            results.append({"id": pid, "status": "rejected", "reason": "funds"})
            continue
        balances[src] -= amount
        balances[dst] += amount
        results.append({"id": pid, "status": "done", "reason": None})
    return {"balances": balances, "results": results}

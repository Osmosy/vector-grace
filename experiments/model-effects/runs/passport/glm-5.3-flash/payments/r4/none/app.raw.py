def solve(data: dict) -> dict:
    balances = {k: float(v) for k, v in data["accounts"].items()}
    seen = set()
    results = []
    for p in data["payments"]:
        pid = p["id"]
        if pid in seen:
            results.append({"id": pid, "status": "duplicate", "reason": None})
            continue
        seen.add(pid)
        src, dst, amount = p["from"], p["to"], p["amount"]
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

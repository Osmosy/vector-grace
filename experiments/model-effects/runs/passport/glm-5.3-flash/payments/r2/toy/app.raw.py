def solve(data: dict) -> dict:
    balances = dict(data.get("accounts", {}))
    results = []
    seen = set()
    for p in data.get("payments", []):
        pid = p["id"]
        if pid in seen:
            results.append({"id": pid, "status": "duplicate", "reason": None})
            continue
        seen.add(pid)
        src, dst, amount = p["from"], p["to"], p["amount"]
        if src not in balances or dst not in balances:
            results.append({"id": pid, "status": "rejected", "reason": "no_account"})
        elif amount > 1000:
            results.append({"id": pid, "status": "rejected", "reason": "limit"})
        elif balances[src] < amount:
            results.append({"id": pid, "status": "rejected", "reason": "funds"})
        else:
            balances[src] -= amount
            balances[dst] += amount
            results.append({"id": pid, "status": "done", "reason": None})
    return {"balances": balances, "results": results}

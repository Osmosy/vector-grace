from decimal import Decimal

LIMIT = 1000


def solve(data: dict) -> dict:
    bal = {k: Decimal(str(v)) for k, v in data["accounts"].items()}
    seen, results = set(), []
    for p in data["payments"]:
        pid, reason = p.get("id"), None
        if pid in seen:
            results.append({"id": pid, "status": "duplicate", "reason": None})
            continue
        seen.add(pid)
        try:
            amount = Decimal(str(p["amount"]))
        except Exception:  # noqa: BLE001 — битая запись не должна ронять остальные
            amount = None
        if p.get("from") not in bal or p.get("to") not in bal:
            reason = "no_account"
        elif amount is None or not amount > 0:
            reason = "bad_amount"
        elif amount > LIMIT:
            reason = "limit"
        elif amount > bal[p["from"]]:
            reason = "funds"
        else:
            bal[p["from"]] -= amount
            bal[p["to"]] += amount
        results.append({"id": pid, "status": "rejected" if reason else "done", "reason": reason})
    return {"balances": {k: float(v) for k, v in bal.items()}, "results": results}

from typing import Any


def solve(data: dict) -> dict:
    accounts: dict[str, float] = dict(data.get("accounts", {}))
    payments: list[dict] = data.get("payments", [])

    balances = {k: float(v) for k, v in accounts.items()}
    results: list[dict[str, Any]] = []
    seen_ids: set[str] = set()

    for payment in payments:
        pid = payment.get("id")
        src = payment.get("from")
        dst = payment.get("to")
        amount = payment.get("amount")

        if pid in seen_ids:
            results.append({"id": pid, "status": "duplicate", "reason": None})
            continue
        seen_ids.add(pid)

        reason = None
        if (
            src not in balances
            or dst not in balances
            or not isinstance(amount, (int, float))
            or isinstance(amount, bool)
        ):
            reason = "no_account"
        elif amount > 1000:
            reason = "limit"
        elif amount < 0 or balances[src] < amount:
            reason = "funds"

        if reason is None:
            balances[src] = balances[src] - amount
            balances[dst] = balances[dst] + amount
            results.append({"id": pid, "status": "done", "reason": None})
        else:
            results.append({"id": pid, "status": "rejected", "reason": reason})

    return {"balances": balances, "results": results}

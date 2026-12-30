# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи payments</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes></log-codes>
# </module-contract>
from typing import Any, Dict, List, Optional


LIMIT = 1000.0


def solve(data: Dict[str, Any]) -> Dict[str, Any]:
    accounts: Dict[str, float] = dict(data.get("accounts", {}))
    payments: List[Dict[str, Any]] = list(data.get("payments", []))

    balances: Dict[str, float] = {k: float(v) for k, v in accounts.items()}
    seen_ids: set = set()
    results: List[Dict[str, Any]] = []

    for payment in payments:
        pid: Optional[str] = payment.get("id")
        src: Optional[str] = payment.get("from")
        dst: Optional[str] = payment.get("to")
        amount = payment.get("amount")

        if pid in seen_ids:
            results.append({"id": pid, "status": "duplicate", "reason": None})
            continue

        seen_ids.add(pid)

        if (
            src not in balances
            or dst not in balances
            or not isinstance(src, str)
            or not isinstance(dst, str)
        ):
            results.append({"id": pid, "status": "rejected", "reason": "no_account"})
            continue

        if amount is None or float(amount) > LIMIT:
            results.append({"id": pid, "status": "rejected", "reason": "limit"})
            continue

        amount = float(amount)

        if balances[src] < amount:
            results.append({"id": pid, "status": "rejected", "reason": "funds"})
            continue

        balances[src] = balances[src] - amount
        balances[dst] = balances[dst] + amount
        results.append({"id": pid, "status": "done", "reason": None})

    return {"balances": balances, "results": results}

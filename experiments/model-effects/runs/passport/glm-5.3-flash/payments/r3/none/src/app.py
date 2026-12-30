# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи payments</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes></log-codes>
# </module-contract>
def solve(data: dict) -> dict:
    accounts = dict(data.get("accounts", {}))
    seen_ids = set()
    results = []
    for payment in data.get("payments", []):
        pid = payment.get("id")
        if pid in seen_ids:
            results.append({"id": pid, "status": "duplicate", "reason": None})
            continue
        seen_ids.add(pid)
        src = payment.get("from")
        dst = payment.get("to")
        amount = payment.get("amount")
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

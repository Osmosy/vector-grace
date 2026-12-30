# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи payments</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes></log-codes>
# </module-contract>
def solve(data: dict) -> dict:
    accounts = {k: float(v) for k, v in data.get("accounts", {}).items()}
    results = []
    seen = set()
    for p in data.get("payments", []):
        pid = p.get("id")
        if pid in seen:
            results.append({"id": pid, "status": "duplicate", "reason": None})
            continue
        seen.add(pid)
        src, dst, amount = p.get("from"), p.get("to"), p.get("amount")
        reason = None
        if src not in accounts or dst not in accounts:
            reason = "no_account"
        elif amount > 1000:
            reason = "limit"
        elif accounts[src] < amount:
            reason = "funds"
        if reason is not None:
            results.append({"id": pid, "status": "rejected", "reason": reason})
        else:
            accounts[src] -= amount
            accounts[dst] += amount
            results.append({"id": pid, "status": "done", "reason": None})
    return {"balances": accounts, "results": results}

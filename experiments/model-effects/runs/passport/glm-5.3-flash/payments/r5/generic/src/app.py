# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи payments</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes></log-codes>
# </module-contract>
def solve(data: dict) -> dict:
    balances = {k: float(v) for k, v in data.get("accounts", {}).items()}
    seen_ids = set()
    results = []

    for payment in data.get("payments", []):
        pid = payment.get("id")

        # REQ-0001: повтор по id не меняет остатки и не проверяется дальше
        if pid in seen_ids:
            results.append({"id": pid, "status": "duplicate", "reason": None})
            continue
        seen_ids.add(pid)

        src = payment.get("from")
        dst = payment.get("to")
        amount = payment.get("amount", 0)

        # REQ-0002
        if src not in balances or dst not in balances:
            results.append({"id": pid, "status": "rejected", "reason": "no_account"})
            continue

        # REQ-0003: не больше 1000, ровно 1000 можно
        if amount > 1000:
            results.append({"id": pid, "status": "rejected", "reason": "limit"})
            continue

        # REQ-0004: денег должно хватать, списать до нуля можно
        if balances[src] < amount:
            results.append({"id": pid, "status": "rejected", "reason": "funds"})
            continue

        balances[src] -= amount
        balances[dst] += amount
        results.append({"id": pid, "status": "done", "reason": None})

    return {"balances": balances, "results": results}

# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи payments</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes>APP.BALANCE.CHANGED APP.FINAL.BALANCE APP.PAYMENT.STATUS</log-codes>
# </module-contract>
from src.log import emit


def solve(data: dict) -> dict:
    accounts = {k: float(v) for k, v in data.get("accounts", {}).items()}
    results = []
    seen = set()

    for attempt, payment in enumerate(data.get("payments", []), start=1):
        pid = payment.get("id")
        src = payment.get("from")
        dst = payment.get("to")
        amount = float(payment.get("amount", 0))

        if pid in seen:
            emit("M-APP", "APP.PAYMENT.STATUS", "c-1", level="INFO",
                 req=["REQ-0001"], detail={"id": pid, "status": "duplicate", "reason": None, "amount": amount})
            results.append({"id": pid, "status": "duplicate", "reason": None})
            continue
        seen.add(pid)

        if src not in accounts or dst not in accounts:
            emit("M-APP", "APP.PAYMENT.STATUS", "c-1", level="INFO",
                 req=["REQ-0002", "REQ-0005"], detail={"id": pid, "status": "rejected", "reason": "no_account", "amount": amount})
            results.append({"id": pid, "status": "rejected", "reason": "no_account"})
            continue

        if amount > 1000:
            emit("M-APP", "APP.PAYMENT.STATUS", "c-1", level="INFO",
                 req=["REQ-0003", "REQ-0005"], detail={"id": pid, "status": "rejected", "reason": "limit", "amount": amount})
            results.append({"id": pid, "status": "rejected", "reason": "limit"})
            continue

        if accounts[src] < amount:
            emit("M-APP", "APP.PAYMENT.STATUS", "c-1", level="INFO",
                 req=["REQ-0004", "REQ-0005"], detail={"id": pid, "status": "rejected", "reason": "funds", "amount": amount})
            results.append({"id": pid, "status": "rejected", "reason": "funds"})
            continue

        accounts[src] -= amount
        accounts[dst] += amount
        emit("M-APP", "APP.BALANCE.CHANGED", "c-1", level="INFO",
             req=["REQ-0003", "REQ-0004"],
             detail={"payment_id": pid, "account": src, "delta": -amount, "attempt": attempt})
        emit("M-APP", "APP.BALANCE.CHANGED", "c-1", level="INFO",
             req=["REQ-0004"],
             detail={"payment_id": pid, "account": dst, "delta": amount, "attempt": attempt})
        emit("M-APP", "APP.PAYMENT.STATUS", "c-1", level="INFO",
             req=["REQ-0003", "REQ-0004"], detail={"id": pid, "status": "done", "reason": None, "amount": amount})
        results.append({"id": pid, "status": "done", "reason": None})

    for account, balance in accounts.items():
        emit("M-APP", "APP.FINAL.BALANCE", "c-1", level="INFO",
             req=["REQ-0004"], detail={"account": account, "balance": balance})

    return {"balances": accounts, "results": results}

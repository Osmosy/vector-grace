# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи payments</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes>BALANCE.SNAPSHOT PAY.DONE PAY.DUPLICATE PAY.REJECTED</log-codes>
# </module-contract>
from src.log import emit


def solve(data: dict) -> dict:
    accounts = dict(data.get("accounts", {}))
    payments = data.get("payments", [])

    emit("M-APP", "BALANCE.SNAPSHOT", "c-1", level="INFO",
         req=["REQ-0005"], detail=dict(accounts))

    results = []
    seen = set()
    for payment in payments:
        pid = payment.get("id")
        src = payment.get("from")
        dst = payment.get("to")
        amount = payment.get("amount")

        if pid in seen:
            emit("M-APP", "PAY.DUPLICATE", "c-1", level="INFO",
                 req=["REQ-0001"], detail={"id": pid})
            results.append({"id": pid, "status": "duplicate", "reason": None})
            continue
        seen.add(pid)

        if src not in accounts or dst not in accounts:
            emit("M-APP", "PAY.REJECTED", "c-1", level="INFO",
                 req=["REQ-0002", "REQ-0005"],
                 detail={"id": pid, "attempt": 1, "reason": "no_account",
                         "from": src, "to": dst, "amount": amount})
            results.append({"id": pid, "status": "rejected", "reason": "no_account"})
            continue

        if amount > 1000:
            emit("M-APP", "PAY.REJECTED", "c-1", level="INFO",
                 req=["REQ-0003", "REQ-0005"],
                 detail={"id": pid, "attempt": 1, "reason": "limit",
                         "from": src, "to": dst, "amount": amount})
            results.append({"id": pid, "status": "rejected", "reason": "limit"})
            continue

        if accounts[src] < amount:
            emit("M-APP", "PAY.REJECTED", "c-1", level="INFO",
                 req=["REQ-0004", "REQ-0005"],
                 detail={"id": pid, "attempt": 1, "reason": "funds",
                         "from": src, "to": dst, "amount": amount,
                         "balance_from_before": accounts[src]})
            results.append({"id": pid, "status": "rejected", "reason": "funds"})
            continue

        accounts[src] = accounts[src] - amount
        accounts[dst] = accounts[dst] + amount
        emit("M-APP", "PAY.DONE", "c-1", level="INFO",
             req=["REQ-0003", "REQ-0004"],
             detail={"id": pid, "attempt": 1, "from": src, "to": dst,
                     "amount": amount, "balance_from_after": accounts[src]})
        results.append({"id": pid, "status": "done", "reason": None})

    return {"balances": accounts, "results": results}

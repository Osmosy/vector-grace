# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи payments</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes>APP.BALANCE.CHANGE APP.BALANCE.SNAPSHOT APP.PAYMENT.ACCEPTED APP.PAYMENT.DUPLICATE APP.PAYMENT.REJECTED</log-codes>
# </module-contract>
from src.log import emit


def solve(data: dict) -> dict:
    accounts = {k: float(v) for k, v in data.get("accounts", {}).items()}
    seen = set()
    results = []

    for payment in data.get("payments", []):
        pid = payment.get("id")
        src = payment.get("from")
        dst = payment.get("to")
        amount = float(payment.get("amount", 0))

        if pid in seen:
            emit("M-APP", "APP.PAYMENT.DUPLICATE", "c-1", level="INFO",
                 req=["REQ-0001"], detail={"payment_id": pid})
            results.append({"id": pid, "status": "duplicate", "reason": None})
            continue

        seen.add(pid)

        reason = None
        if src not in accounts or dst not in accounts:
            reason = "no_account"
        elif amount > 1000:
            reason = "limit"
        elif accounts[src] < amount:
            reason = "funds"

        if reason is not None:
            emit("M-APP", "APP.PAYMENT.REJECTED", "c-1", level="INFO",
                 req=["REQ-0002", "REQ-0003", "REQ-0004", "REQ-0005"],
                 detail={"payment_id": pid, "reason": reason, "amount": amount})
            results.append({"id": pid, "status": "rejected", "reason": reason})
            continue

        accounts[src] -= amount
        accounts[dst] += amount

        emit("M-APP", "APP.PAYMENT.ACCEPTED", "c-1", level="INFO",
             req=["REQ-0003", "REQ-0004"],
             detail={"payment_id": pid, "amount": amount})
        emit("M-APP", "APP.BALANCE.CHANGE", "c-1", level="INFO",
             req=["REQ-0001", "REQ-0005"],
             detail={"payment_id": pid, "account": src, "delta": -amount})
        emit("M-APP", "APP.BALANCE.CHANGE", "c-1", level="INFO",
             req=["REQ-0001", "REQ-0005"],
             detail={"payment_id": pid, "account": dst, "delta": amount})
        emit("M-APP", "APP.BALANCE.SNAPSHOT", "c-1", level="INFO",
             req=["REQ-0004"],
             detail={"account": src, "balance": accounts[src]})
        emit("M-APP", "APP.BALANCE.SNAPSHOT", "c-1", level="INFO",
             req=["REQ-0004"],
             detail={"account": dst, "balance": accounts[dst]})

        results.append({"id": pid, "status": "done", "reason": None})

    return {"balances": accounts, "results": results}

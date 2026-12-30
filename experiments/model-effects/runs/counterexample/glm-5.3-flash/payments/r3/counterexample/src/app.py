# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи payments</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes>APP.BALANCE APP.PAYMENT.DONE APP.PAYMENT.DUPLICATE APP.PAYMENT.REJECTED</log-codes>
# </module-contract>
from src.log import emit

LIMIT = 1000.0


def solve(data: dict) -> dict:
    balances = dict(data.get("accounts", {}))
    seen = set()
    results = []

    for account, balance in balances.items():
        emit("M-APP", "APP.BALANCE", "c-1", level="INFO", req=["REQ-0005"],
             detail={"account": account, "balance": balance})

    for payment in data.get("payments", []):
        pid = payment["id"]
        src = payment["from"]
        dst = payment["to"]
        amount = float(payment["amount"])
        req = ["REQ-0001", "REQ-0002", "REQ-0003", "REQ-0004", "REQ-0005"]

        if pid in seen:
            emit("M-APP", "APP.PAYMENT.DUPLICATE", "c-1", level="INFO", req=["REQ-0001"],
                 detail={"id": pid, "from": src, "to": dst, "amount": amount})
            results.append({"id": pid, "status": "duplicate", "reason": None})
        else:
            seen.add(pid)

            reason = None
            if src not in balances or dst not in balances:
                reason = "no_account"
            elif amount > LIMIT:
                reason = "limit"
            elif balances[src] < amount:
                reason = "funds"

            if reason is not None:
                emit("M-APP", "APP.PAYMENT.REJECTED", "c-1", level="INFO", req=req,
                     detail={"id": pid, "from": src, "to": dst, "amount": amount, "reason": reason})
                results.append({"id": pid, "status": "rejected", "reason": reason})
            else:
                balances[src] -= amount
                balances[dst] += amount
                emit("M-APP", "APP.PAYMENT.DONE", "c-1", level="INFO", req=req,
                     detail={"id": pid, "from": src, "to": dst, "amount": amount})
                results.append({"id": pid, "status": "done", "reason": None})

        for account, balance in balances.items():
            emit("M-APP", "APP.BALANCE", "c-1", level="INFO", req=["REQ-0005"],
                 detail={"account": account, "balance": balance})

    return {"balances": balances, "results": results}

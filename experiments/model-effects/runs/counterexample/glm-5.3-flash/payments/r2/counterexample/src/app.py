# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи payments</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes>APP.BALANCE APP.PAYMENT.APPLIED APP.PAYMENT.DUPLICATE APP.PAYMENT.REJECTED</log-codes>
# </module-contract>
from src.log import emit

LIMIT = 1000.0


def solve(data: dict) -> dict:
    balances = {k: float(v) for k, v in data["accounts"].items()}
    seen = set()
    results = []

    for attempt, payment in enumerate(data["payments"], start=1):
        pid = payment["id"]
        src = payment["from"]
        dst = payment["to"]
        amount = float(payment["amount"])

        if pid in seen:
            emit("M-APP", "APP.PAYMENT.DUPLICATE", "c-1", level="INFO",
                 req=["REQ-0001"],
                 detail={"id": pid, "attempt": attempt, "amount": amount})
            results.append({"id": pid, "status": "duplicate", "reason": None})
            continue

        seen.add(pid)

        if src not in balances or dst not in balances:
            emit_rejected(pid, attempt, amount, "no_account", src, dst)
            results.append({"id": pid, "status": "rejected", "reason": "no_account"})
            continue

        if amount > LIMIT:
            emit_rejected(pid, attempt, amount, "limit", src, dst)
            results.append({"id": pid, "status": "rejected", "reason": "limit"})
            continue

        if balances[src] < amount:
            emit_rejected(pid, attempt, amount, "funds", src, dst)
            results.append({"id": pid, "status": "rejected", "reason": "funds"})
            continue

        balances[src] -= amount
        balances[dst] += amount

        emit("M-APP", "APP.PAYMENT.APPLIED", "c-1", level="INFO",
             req=["REQ-0001", "REQ-0003", "REQ-0004"],
             detail={"id": pid, "attempt": attempt, "amount": amount,
                     "from": src, "to": dst})
        emit("M-APP", "APP.BALANCE", "c-1", level="INFO",
             req=["REQ-0004", "REQ-0005"],
             detail={"payment": pid, "account": src, "balance": balances[src]})
        emit("M-APP", "APP.BALANCE", "c-1", level="INFO",
             req=["REQ-0004", "REQ-0005"],
             detail={"payment": pid, "account": dst, "balance": balances[dst]})

        results.append({"id": pid, "status": "done", "reason": None})

    return {"balances": balances, "results": results}


def emit_rejected(pid: str, attempt: int, amount: float, reason: str,
                  src: str, dst: str) -> None:
    emit("M-APP", "APP.PAYMENT.REJECTED", "c-1", level="INFO",
         req=["REQ-0002", "REQ-0003", "REQ-0004", "REQ-0005"],
         detail={"id": pid, "attempt": attempt, "amount": amount,
                 "reason": reason, "from": src, "to": dst})

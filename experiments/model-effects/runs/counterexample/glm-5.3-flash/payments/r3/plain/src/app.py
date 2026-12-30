# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи payments</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes>APP.BALANCE.CHANGED APP.BALANCES.AFTER_DUPLICATE APP.BALANCES.FINAL APP.PAYMENT.DONE APP.PAYMENT.DUPLICATE APP.PAYMENT.REJECTED</log-codes>
# </module-contract>
from src.log import emit


def solve(data: dict) -> dict:
    balances = {k: float(v) for k, v in data["accounts"].items()}
    seen = set()
    results = []

    for payment in data["payments"]:
        pid = payment["id"]
        src = payment["from"]
        dst = payment["to"]
        amount = float(payment["amount"])

        if pid in seen:
            emit("M-APP", "APP.PAYMENT.DUPLICATE", pid, level="INFO",
                 req=["REQ-0001"], detail={"id": pid})
            emit("M-APP", "APP.BALANCES.AFTER_DUPLICATE", pid, level="INFO",
                 req=["REQ-0001"], detail={"id": pid, "balances": dict(balances)})
            results.append({"id": pid, "status": "duplicate", "reason": None})
            continue

        seen.add(pid)

        if src not in balances or dst not in balances:
            emit("M-APP", "APP.PAYMENT.REJECTED", pid, level="INFO",
                 req=["REQ-0002"],
                 detail={"id": pid, "reason": "no_account",
                         "side": "from" if src not in balances else "to",
                         "amount": amount, "payment_status": "rejected"})
            results.append({"id": pid, "status": "rejected", "reason": "no_account"})
            continue

        if amount > 1000:
            emit("M-APP", "APP.PAYMENT.REJECTED", pid, level="INFO",
                 req=["REQ-0003"],
                 detail={"id": pid, "reason": "limit", "amount": amount,
                         "payment_status": "rejected"})
            results.append({"id": pid, "status": "rejected", "reason": "limit"})
            continue

        if balances[src] < amount:
            emit("M-APP", "APP.PAYMENT.REJECTED", pid, level="INFO",
                 req=["REQ-0004"],
                 detail={"id": pid, "reason": "funds", "amount": amount,
                         "payment_status": "rejected"})
            results.append({"id": pid, "status": "rejected", "reason": "funds"})
            continue

        balances[src] -= amount
        balances[dst] += amount
        emit("M-APP", "APP.BALANCE.CHANGED", pid, level="INFO",
             req=["REQ-0001", "REQ-0005"],
             detail={"id": pid, "due_to": pid, "payment_status": "done",
                     "amount": amount, "from": src, "to": dst})
        emit("M-APP", "APP.PAYMENT.DONE", pid, level="INFO",
             req=["REQ-0003", "REQ-0004"],
             detail={"id": pid, "amount": amount,
                     "from_balance_after": balances[src],
                     "to_balance_after": balances[dst]})
        results.append({"id": pid, "status": "done", "reason": None})

    emit("M-APP", "APP.BALANCES.FINAL", "final", level="INFO",
         req=["REQ-0005"], detail={"balances": dict(balances)})

    return {"balances": balances, "results": results}

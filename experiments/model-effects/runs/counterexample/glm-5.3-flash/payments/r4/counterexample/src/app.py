# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи payments</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes>APP.BALANCE.CHANGE APP.PAYMENT.ACCEPTED APP.PAYMENT.DUPLICATE APP.PAYMENT.REJECTED</log-codes>
# </module-contract>
from src.log import emit


def solve(data: dict) -> dict:
    accounts = dict(data.get("accounts", {}))
    payments = data.get("payments", [])
    seen = set()
    attempt = {}
    results = []

    for p in payments:
        pid = p["id"]
        attempt[pid] = attempt.get(pid, 0) + 1
        att = attempt[pid]

        if pid in seen:
            emit("M-APP", "APP.PAYMENT.DUPLICATE", "c-1", level="INFO",
                 req=["REQ-0001"], detail={"id": pid, "attempt": att})
            results.append({"id": pid, "status": "duplicate", "reason": None})
            continue

        seen.add(pid)
        frm = p.get("from")
        to = p.get("to")
        amount = p.get("amount")

        reason = None
        if frm not in accounts or to not in accounts:
            reason = "no_account"
        elif amount > 1000:
            reason = "limit"
        elif accounts[frm] < amount:
            reason = "funds"

        if reason is not None:
            emit("M-APP", "APP.PAYMENT.REJECTED", "c-1", level="INFO",
                 req=["REQ-0002", "REQ-0003", "REQ-0004", "REQ-0005"],
                 detail={"id": pid, "attempt": att, "reason": reason,
                         "amount": amount, "from": frm, "to": to})
            results.append({"id": pid, "status": "rejected", "reason": reason})
            continue

        emit("M-APP", "APP.PAYMENT.ACCEPTED", "c-1", level="INFO",
             req=["REQ-0003", "REQ-0004"],
             detail={"id": pid, "attempt": att, "amount": amount,
                     "from": frm, "to": to})

        accounts[frm] = round(accounts[frm] - amount, 10)
        accounts[to] = round(accounts[to] + amount, 10)

        emit("M-APP", "APP.BALANCE.CHANGE", "c-1", level="INFO",
             req=["REQ-0001", "REQ-0004", "REQ-0005"],
             detail={"payment_id": pid, "attempt": att, "account": frm,
                     "delta": -amount, "balance_after": accounts[frm]})
        emit("M-APP", "APP.BALANCE.CHANGE", "c-1", level="INFO",
             req=["REQ-0001", "REQ-0004", "REQ-0005"],
             detail={"payment_id": pid, "attempt": att, "account": to,
                     "delta": amount, "balance_after": accounts[to]})

        results.append({"id": pid, "status": "done", "reason": None})

    return {"balances": accounts, "results": results}

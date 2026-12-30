# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи payments</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes>APP.BALANCE.CHANGE APP.PAYMENT.DONE APP.PAYMENT.DUPLICATE APP.PAYMENT.REJECTED</log-codes>
# </module-contract>
import src.log as log


def solve(data: dict) -> dict:
    balances = dict(data.get("accounts", {}))
    seen_ids = set()
    results = []

    for payment in data.get("payments", []):
        pid = payment.get("id")
        src = payment.get("from")
        dst = payment.get("to")
        amount = payment.get("amount")

        if pid in seen_ids:
            log.emit("M-APP", "APP.PAYMENT.DUPLICATE", "c-1", level="INFO",
                     req=["REQ-0001"],
                     detail={"id": pid, "from": src, "to": dst,
                             "amount": amount, "payment_status": "duplicate"})
            results.append({"id": pid, "status": "duplicate", "reason": None})
            continue

        seen_ids.add(pid)

        if src not in balances or dst not in balances:
            log.emit("M-APP", "APP.PAYMENT.REJECTED", "c-1", level="INFO",
                     req=["REQ-0002"],
                     detail={"id": pid, "from": src, "to": dst,
                             "amount": amount, "reason": "no_account",
                             "payment_id": pid, "payment_status": "rejected"})
            results.append({"id": pid, "status": "rejected", "reason": "no_account"})
            continue

        if amount > 1000:
            log.emit("M-APP", "APP.PAYMENT.REJECTED", "c-1", level="INFO",
                     req=["REQ-0003"],
                     detail={"id": pid, "from": src, "to": dst,
                             "amount": amount, "reason": "limit",
                             "payment_id": pid, "payment_status": "rejected"})
            results.append({"id": pid, "status": "rejected", "reason": "limit"})
            continue

        if balances[src] < amount:
            log.emit("M-APP", "APP.PAYMENT.REJECTED", "c-1", level="INFO",
                     req=["REQ-0004"],
                     detail={"id": pid, "from": src, "to": dst,
                             "amount": amount, "reason": "funds",
                             "payment_id": pid, "payment_status": "rejected"})
            results.append({"id": pid, "status": "rejected", "reason": "funds"})
            continue

        balances[src] -= amount
        balances[dst] += amount
        log.emit("M-APP", "APP.PAYMENT.DONE", "c-1", level="INFO",
                 req=["REQ-0004"],
                 detail={"id": pid, "from": src, "to": dst,
                         "amount": amount, "payment_status": "done"})
        log.emit("M-APP", "APP.BALANCE.CHANGE", "c-1", level="INFO",
                 req=["REQ-0005"],
                 detail={"id": pid, "payment_id": pid, "account": src,
                         "amount": amount, "balance_after": balances[src],
                         "payment_status": "done"})
        log.emit("M-APP", "APP.BALANCE.CHANGE", "c-1", level="INFO",
                 req=["REQ-0005"],
                 detail={"id": pid, "payment_id": pid, "account": dst,
                         "amount": amount, "balance_after": balances[dst],
                         "payment_status": "done"})
        results.append({"id": pid, "status": "done", "reason": None})

    return {"balances": balances, "results": results}

# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи payments</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes>APP.BALANCE_CHANGED APP.PAYMENT_RESULT</log-codes>
# </module-contract>
from src.log import emit


def solve(data: dict) -> dict:
    balances = dict(data.get("accounts") or {})
    payments = list(data.get("payments") or [])
    results = []
    seen_status = {}

    for payment in payments:
        pid = payment.get("id")
        source = payment.get("from")
        target = payment.get("to")
        amount = payment.get("amount", 0)

        accounts_exist = source in balances and target in balances
        funds_enough = accounts_exist and balances[source] >= amount

        if pid in seen_status:
            prior_status = seen_status[pid]
            result = {"id": pid, "status": "duplicate", "reason": None}
            results.append(result)

            emit(
                "M-APP",
                "APP.PAYMENT_RESULT",
                "c-1",
                level="INFO",
                req=["REQ-0001"],
                detail={
                    "id": pid,
                    "amount": amount,
                    "accounts_exist": accounts_exist,
                    "duplicate": True,
                    "funds_enough": funds_enough,
                    "status": "duplicate",
                    "reason": None,
                    "prior_status": prior_status,
                },
            )
            continue

        if not accounts_exist:
            status = "rejected"
            reason = "no_account"
        elif amount > 1000:
            status = "rejected"
            reason = "limit"
        elif not funds_enough:
            status = "rejected"
            reason = "funds"
        else:
            status = "done"
            reason = None

        seen_status[pid] = status
        result = {"id": pid, "status": status, "reason": reason}
        results.append(result)

        emit(
            "M-APP",
            "APP.PAYMENT_RESULT",
            "c-1",
            level="INFO",
            req=["REQ-0001", "REQ-0002", "REQ-0003", "REQ-0004", "REQ-0005"],
            detail={
                "id": pid,
                "amount": amount,
                "accounts_exist": accounts_exist,
                "duplicate": False,
                "funds_enough": funds_enough,
                "status": status,
                "reason": reason,
            },
        )

        if status == "done":
            balances[source] = balances[source] - amount
            balances[target] = balances[target] + amount

            emit(
                "M-APP",
                "APP.BALANCE_CHANGED",
                "c-1",
                level="INFO",
                req=["REQ-0004", "REQ-0005"],
                detail={
                    "id": pid,
                    "amount": amount,
                    "duplicate": False,
                    "payment_status": "done",
                    "source_after": balances[source],
                    "destination_after": balances[target],
                },
            )

    return {"balances": balances, "results": results}

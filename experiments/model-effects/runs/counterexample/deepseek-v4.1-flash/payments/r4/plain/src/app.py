# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи payments</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes>APP.BALANCE.CHANGED APP.PAYMENT.RESULT</log-codes>
# </module-contract>
from src.log import emit


def solve(data: dict) -> dict:
    balances = dict(data.get("accounts", {}))
    payments = data.get("payments", [])
    results = []
    seen = {}

    for payment in payments:
        pid = payment.get("id")
        source = payment.get("from")
        target = payment.get("to")
        amount = payment.get("amount")

        if pid in seen:
            previous = seen[pid]
            detail = {
                "id": pid,
                "status": "duplicate",
                "reason": None,
                "previous_status": previous["status"],
                "previous_reason": previous["reason"],
                "source_delta": 0,
                "target_delta": 0,
                "amount": amount,
                "accounts_exist": source in balances and target in balances,
            }
            emit(
                "M-APP",
                "APP.PAYMENT.RESULT",
                "c-1",
                level="INFO",
                req=["REQ-0001"],
                detail=detail,
            )
            results.append({"id": pid, "status": "duplicate", "reason": None})
            continue

        source_exists = source in balances
        target_exists = target in balances
        accounts_exist = source_exists and target_exists

        missing_side = None
        if not accounts_exist:
            if not source_exists and not target_exists:
                missing_side = "both"
            elif not source_exists:
                missing_side = "from"
            else:
                missing_side = "to"

        status = "rejected"
        reason = None
        source_delta = 0
        target_delta = 0
        funds_sufficient = False
        shortfall = 0
        exact_balance = False
        source_balance_after = balances[source] if source_exists else None

        if not accounts_exist:
            reason = "no_account"
        else:
            available = balances[source]
            funds_sufficient = amount <= available
            shortfall = max(0, amount - available)
            exact_balance = amount == available

            if amount > 1000:
                reason = "limit"
            elif amount > available:
                reason = "funds"
                funds_sufficient = False
                shortfall = amount - available
                exact_balance = False
            else:
                status = "done"
                reason = None
                funds_sufficient = True
                shortfall = 0
                balances[source] = available - amount
                balances[target] = balances[target] + amount
                source_delta = -amount
                target_delta = amount
                source_balance_after = balances[source]

        if reason == "no_account":
            req = ["REQ-0002", "REQ-0005"]
        elif reason == "limit":
            req = ["REQ-0003", "REQ-0005"]
        elif reason == "funds":
            req = ["REQ-0004", "REQ-0005"]
        else:
            req = ["REQ-0003", "REQ-0004"]

        detail = {
            "id": pid,
            "status": status,
            "reason": reason,
            "amount": amount,
            "accounts_exist": accounts_exist,
            "missing_side": missing_side,
            "funds_sufficient": funds_sufficient,
            "shortfall": shortfall,
            "exact_balance": exact_balance,
            "source_delta": source_delta,
            "target_delta": target_delta,
            "source_balance_after": source_balance_after,
        }
        emit(
            "M-APP",
            "APP.PAYMENT.RESULT",
            "c-1",
            level="INFO",
            req=req,
            detail=detail,
        )

        seen[pid] = {"status": status, "reason": reason}
        results.append({"id": pid, "status": status, "reason": reason})

        if status == "done":
            emit(
                "M-APP",
                "APP.BALANCE.CHANGED",
                "c-1",
                level="INFO",
                req=["REQ-0005"],
                detail={
                    "payment_outcome": "done",
                    "id": pid,
                    "from": source,
                    "to": target,
                    "amount": amount,
                    "source_balance_after": balances[source],
                    "target_balance_after": balances[target],
                },
            )

    return {"balances": balances, "results": results}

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
    payments = list(data.get("payments", []))
    results = []
    seen_status = {}

    for payment in payments:
        payment_id = payment.get("id")
        source = payment.get("from")
        destination = payment.get("to")
        amount = payment.get("amount")

        if payment_id in seen_status:
            results.append({
                "id": payment_id,
                "status": "duplicate",
                "reason": None,
            })
            emit(
                "M-APP",
                "APP.PAYMENT.RESULT",
                "c-1",
                level="INFO",
                req=["REQ-0001"],
                detail={
                    "payment_id": payment_id,
                    "from": source,
                    "to": destination,
                    "amount": amount,
                    "id_seen_before": True,
                    "previous_status": seen_status[payment_id],
                    "status": "duplicate",
                    "reason": None,
                    "balance_changed": False,
                },
            )
            continue

        from_exists = source in balances
        to_exists = destination in balances
        account_exists = from_exists and to_exists
        missing_from = not from_exists
        missing_to = not to_exists
        limit_exceeded = amount > 1000
        funds_sufficient = from_exists and balances[source] >= amount

        if not account_exists:
            status = "rejected"
            reason = "no_account"
        elif limit_exceeded:
            status = "rejected"
            reason = "limit"
        elif not funds_sufficient:
            status = "rejected"
            reason = "funds"
        else:
            status = "done"
            reason = None

        balance_changed = False
        exhausts_balance = False
        source_balance_after = balances[source] if from_exists else None

        if status == "done":
            before = dict(balances)
            balances[source] = balances[source] - amount
            balances[destination] = balances[destination] + amount
            balance_changed = balances != before
            source_balance_after = balances[source]
            exhausts_balance = balances[source] == 0

            if balances[source] != before.get(source):
                emit(
                    "M-APP",
                    "APP.BALANCE.CHANGED",
                    "c-1",
                    level="INFO",
                    req=["REQ-0004"],
                    detail={
                        "payment_id": payment_id,
                        "payment_status": "done",
                        "account": source,
                        "account_role": "from",
                        "before_balance": before[source],
                        "after_balance": balances[source],
                    },
                )
            if balances[destination] != before.get(destination):
                emit(
                    "M-APP",
                    "APP.BALANCE.CHANGED",
                    "c-1",
                    level="INFO",
                    req=["REQ-0004"],
                    detail={
                        "payment_id": payment_id,
                        "payment_status": "done",
                        "account": destination,
                        "account_role": "to",
                        "before_balance": before[destination],
                        "after_balance": balances[destination],
                    },
                )

        seen_status[payment_id] = status
        results.append({
            "id": payment_id,
            "status": status,
            "reason": reason,
        })

        emit(
            "M-APP",
            "APP.PAYMENT.RESULT",
            "c-1",
            level="INFO",
            req=[
                "REQ-0002",
                "REQ-0003",
                "REQ-0004",
                "REQ-0005",
            ],
            detail={
                "payment_id": payment_id,
                "from": source,
                "to": destination,
                "amount": amount,
                "id_seen_before": False,
                "previous_status": None,
                "status": status,
                "reason": reason,
                "account_exists": account_exists,
                "missing_from": missing_from,
                "missing_to": missing_to,
                "limit_exceeded": limit_exceeded,
                "funds_sufficient": funds_sufficient,
                "balance_changed": balance_changed,
                "exhausts_balance": exhausts_balance,
                "source_balance_after": source_balance_after,
            },
        )

    return {
        "balances": balances,
        "results": results,
    }

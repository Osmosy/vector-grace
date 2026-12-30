# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи payments</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes>APP.BALANCE.CHANGED APP.PAYMENT.RESULT</log-codes>
# </module-contract>
from decimal import Decimal

from src.log import emit


def _d(value):
    return Decimal(str(value))


def _num(value):
    if value == value.to_integral_value():
        return int(value)
    return float(value)


def solve(data: dict) -> dict:
    accounts_in = data.get("accounts", {}) or {}
    payments = data.get("payments", []) or []

    balances = {name: _d(amount) for name, amount in accounts_in.items()}
    seen_status = {}
    results = []

    for payment in payments:
        payment_id = payment.get("id")
        from_account = payment.get("from")
        to_account = payment.get("to")
        amount = _d(payment.get("amount", 0))
        amount_out = _num(amount)

        if payment_id in seen_status:
            prior_status = seen_status[payment_id]
            detail = {
                "id": payment_id,
                "first_occurrence": False,
                "prior_status": prior_status,
                "status": "duplicate",
                "reason": None,
                "balance_changed": False,
                "amount": amount_out,
            }
            emit(
                "M-APP",
                "APP.PAYMENT.RESULT",
                "c-1",
                level="INFO",
                req=["REQ-0001"],
                detail=detail,
            )
            results.append({"id": payment_id, "status": "duplicate", "reason": None})
            continue

        from_exists = from_account in balances
        to_exists = to_account in balances
        accounts_exist = from_exists and to_exists
        missing_account = not accounts_exist

        if not from_exists:
            missing_role = "from"
        elif not to_exists:
            missing_role = "to"
        else:
            missing_role = None

        over_limit = amount > Decimal("1000")

        if from_exists:
            balance = balances[from_account]
            if balance > amount:
                funds_relation = "surplus"
            elif balance == amount:
                funds_relation = "exact"
            else:
                funds_relation = "short"
        else:
            funds_relation = "unknown"

        if missing_account:
            status = "rejected"
            reason = "no_account"
        elif over_limit:
            status = "rejected"
            reason = "limit"
        elif funds_relation == "short":
            status = "rejected"
            reason = "funds"
        else:
            status = "done"
            reason = None

        balance_changed = status == "done"

        detail = {
            "id": payment_id,
            "first_occurrence": True,
            "accounts_exist": accounts_exist,
            "missing_account": missing_account,
            "missing_role": missing_role,
            "over_limit": over_limit,
            "amount": amount_out,
            "funds_relation": funds_relation,
            "status": status,
            "reason": reason,
            "balance_changed": balance_changed,
        }
        emit(
            "M-APP",
            "APP.PAYMENT.RESULT",
            "c-1",
            level="INFO",
            req=["REQ-0002", "REQ-0003", "REQ-0004", "REQ-0005"],
            detail=detail,
        )

        seen_status[payment_id] = status

        if status == "done":
            balances[from_account] -= amount
            balances[to_account] += amount
            after_balance = balances[from_account]
            emit(
                "M-APP",
                "APP.BALANCE.CHANGED",
                "c-1",
                level="INFO",
                req=["REQ-0004", "REQ-0005"],
                detail={
                    "id": payment_id,
                    "payment_outcome": "done",
                    "amount": amount_out,
                    "funds_relation": funds_relation,
                    "after_balance": _num(after_balance),
                },
            )

        results.append({"id": payment_id, "status": status, "reason": reason})

    return {
        "balances": {name: _num(balance) for name, balance in balances.items()},
        "results": results,
    }

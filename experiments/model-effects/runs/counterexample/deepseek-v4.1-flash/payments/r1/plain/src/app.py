# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи payments</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes>APP.BALANCE.UPDATED APP.PAYMENT.RESULT</log-codes>
# </module-contract>
from src.log import emit

LIMIT = 1000


def solve(data: dict) -> dict:
    accounts = dict(data.get("accounts", {}))
    payments = data.get("payments", [])
    results = []
    seen_status = {}

    for payment in payments:
        payment_id = payment.get("id")
        source = payment.get("from")
        target = payment.get("to")
        amount = payment.get("amount", 0)

        missing_from = source not in accounts
        missing_to = target not in accounts
        missing_account = missing_from or missing_to
        if missing_from:
            missing_side = "from"
        elif missing_to:
            missing_side = "to"
        else:
            missing_side = None

        amount_gt_limit = amount > LIMIT
        amount_eq_limit = amount == LIMIT
        available = accounts.get(source, 0)
        insufficient_funds = available < amount
        exact_balance_used = source in accounts and accounts[source] == amount

        duplicate = payment_id in seen_status
        duplicate_of_rejected = (
            duplicate and seen_status.get(payment_id) == "rejected"
        )
        duplicate_request_has_reject_condition = (
            missing_account or amount_gt_limit or insufficient_funds
        )

        balance_changed = False
        balance_after_zero = False

        if duplicate:
            status = "duplicate"
            reason = None
        elif missing_account:
            status = "rejected"
            reason = "no_account"
        elif amount_gt_limit:
            status = "rejected"
            reason = "limit"
        elif insufficient_funds:
            status = "rejected"
            reason = "funds"
        else:
            status = "done"
            reason = None

            if not duplicate:
                old_source = accounts[source]
                old_target = accounts[target]

                if source != target:
                    accounts[source] = old_source - amount
                    accounts[target] = old_target + amount
                    balance_changed = (
                        accounts[source] != old_source
                        or accounts[target] != old_target
                    )
                    balance_after_zero = accounts[source] == 0
                else:
                    balance_changed = False
                    balance_after_zero = accounts[source] == 0

        if not duplicate:
            seen_status[payment_id] = status

        results.append(
            {"id": payment_id, "status": status, "reason": reason}
        )

        detail = {
            "id": payment_id,
            "status": status,
            "reason": reason,
            "balance_changed": balance_changed,
            "balance_after_zero": balance_after_zero,
            "missing_account": missing_account,
            "missing_side": missing_side,
            "amount_gt_limit": amount_gt_limit,
            "amount_eq_limit": amount_eq_limit,
            "insufficient_funds": insufficient_funds,
            "exact_balance_used": exact_balance_used,
            "duplicate_of_rejected": duplicate_of_rejected,
            "duplicate_request_has_reject_condition": (
                duplicate_request_has_reject_condition
            ),
        }

        emit(
            "M-APP",
            "APP.PAYMENT.RESULT",
            "c-1",
            level="INFO",
            req=[
                "REQ-0001",
                "REQ-0002",
                "REQ-0003",
                "REQ-0004",
                "REQ-0005",
            ],
            detail=detail,
        )

        if status == "done" and balance_changed:
            for account in (source, target):
                emit(
                    "M-APP",
                    "APP.BALANCE.UPDATED",
                    "c-1",
                    level="INFO",
                    req=["REQ-0003", "REQ-0004", "REQ-0005"],
                    detail={
                        "payment_id": payment_id,
                        "account": account,
                        "new_balance": accounts[account],
                        "payment_status": "done",
                        "reason": None,
                        "amount_gt_limit": amount_gt_limit,
                        "amount_eq_limit": amount_eq_limit,
                        "insufficient_funds": False,
                        "exact_balance_used": exact_balance_used,
                    },
                )

    return {"balances": accounts, "results": results}

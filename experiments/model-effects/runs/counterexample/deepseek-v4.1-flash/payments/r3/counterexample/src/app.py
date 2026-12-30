# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи payments</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes>APP.BALANCE_CHANGED APP.PAYMENT_RESULT</log-codes>
# </module-contract>
from decimal import Decimal
from src.log import emit

_LIMIT = Decimal("1000")


def _to_decimal(value):
    if isinstance(value, Decimal):
        return value
    return Decimal(str(value))


def _to_number(value):
    if value == value.to_integral_value():
        return int(value)
    return float(value)


def _add_reqs(target, *reqs):
    for req in reqs:
        if req not in target:
            target.append(req)


def solve(data: dict) -> dict:
    balances = {
        account: _to_decimal(balance)
        for account, balance in data.get("accounts", {}).items()
    }

    seen_ids = set()
    results = []
    rejected_count = 0

    for index, payment in enumerate(data.get("payments", []), start=1):
        payment_id = payment.get("id")
        source = payment.get("from")
        target = payment.get("to")
        amount = _to_decimal(payment.get("amount", 0))

        source_before = balances.get(source)
        status = None
        reason = None

        if payment_id in seen_ids:
            status = "duplicate"
            reason = None
        else:
            seen_ids.add(payment_id)

            if source not in balances or target not in balances:
                status = "rejected"
                reason = "no_account"
            elif amount > _LIMIT:
                status = "rejected"
                reason = "limit"
            elif source_before < amount:
                status = "rejected"
                reason = "funds"
            else:
                status = "done"
                reason = None

        reqs = ["REQ-0001"]

        if status == "rejected":
            _add_reqs(reqs, "REQ-0005")
            if reason == "no_account":
                _add_reqs(reqs, "REQ-0002")
            elif reason == "limit":
                _add_reqs(reqs, "REQ-0003")
            elif reason == "funds":
                _add_reqs(reqs, "REQ-0004")
        elif status == "done":
            if amount == _LIMIT:
                _add_reqs(reqs, "REQ-0003")
            elif source_before is not None and amount == source_before:
                _add_reqs(reqs, "REQ-0004")
            if rejected_count > 0:
                _add_reqs(reqs, "REQ-0005")

        results.append({
            "id": payment_id,
            "status": status,
            "reason": reason,
        })

        emit(
            "M-APP",
            "APP.PAYMENT_RESULT",
            "c-1",
            level="INFO",
            req=reqs,
            detail={
                "index": index,
                "id": payment_id,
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
                req=list(reqs),
                detail={
                    "index": index,
                    "id": payment_id,
                    "from": source,
                    "to": target,
                    "amount": _to_number(amount),
                    "from_balance_after": _to_number(balances[source]),
                    "to_balance_after": _to_number(balances[target]),
                },
            )
        elif status == "rejected":
            rejected_count += 1

    return {
        "balances": {
            account: _to_number(balance)
            for account, balance in balances.items()
        },
        "results": results,
    }

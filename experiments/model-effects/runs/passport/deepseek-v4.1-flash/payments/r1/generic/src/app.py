# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи payments</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes></log-codes>
# </module-contract>
from decimal import Decimal, localcontext


_MAX_PAYMENT = Decimal("1000")


def _as_decimal(value) -> Decimal:
    if isinstance(value, Decimal):
        return value
    return Decimal(str(value))


def _as_output_number(value: Decimal):
    result = float(value)
    return 0.0 if result == 0 else result


def solve(data: dict) -> dict:
    accounts = data.get("accounts", {}) or {}
    payments = data.get("payments", []) or []

    with localcontext() as ctx:
        ctx.prec = 60

        balances = {
            account: _as_decimal(balance)
            for account, balance in accounts.items()
        }

        seen_ids = set()
        results = []

        for payment in payments:
            payment_id = payment.get("id")

            if payment_id in seen_ids:
                results.append({
                    "id": payment_id,
                    "status": "duplicate",
                    "reason": None,
                })
                continue

            seen_ids.add(payment_id)

            source = payment.get("from")
            destination = payment.get("to")

            if source not in balances or destination not in balances:
                results.append({
                    "id": payment_id,
                    "status": "rejected",
                    "reason": "no_account",
                })
                continue

            amount = _as_decimal(payment.get("amount"))

            if amount > _MAX_PAYMENT:
                results.append({
                    "id": payment_id,
                    "status": "rejected",
                    "reason": "limit",
                })
                continue

            if balances[source] < amount:
                results.append({
                    "id": payment_id,
                    "status": "rejected",
                    "reason": "funds",
                })
                continue

            balances[source] -= amount
            balances[destination] += amount

            results.append({
                "id": payment_id,
                "status": "done",
                "reason": None,
            })

        output_balances = {
            account: _as_output_number(balance)
            for account, balance in balances.items()
        }

    return {
        "balances": output_balances,
        "results": results,
    }

# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи payments</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes></log-codes>
# </module-contract>
def solve(data: dict) -> dict:
    accounts = dict(data.get("accounts", {}))
    payments = data.get("payments", [])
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
        target = payment.get("to")
        amount = payment.get("amount")

        reason = None

        if source not in accounts or target not in accounts:
            reason = "no_account"
        elif amount > 1000:
            reason = "limit"
        elif accounts[source] < amount:
            reason = "funds"

        if reason is not None:
            results.append({
                "id": payment_id,
                "status": "rejected",
                "reason": reason,
            })
            continue

        accounts[source] -= amount
        accounts[target] += amount

        results.append({
            "id": payment_id,
            "status": "done",
            "reason": None,
        })

    return {
        "balances": accounts,
        "results": results,
    }

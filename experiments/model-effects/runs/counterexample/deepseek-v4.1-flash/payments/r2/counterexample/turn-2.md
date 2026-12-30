<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 6414, "completion_tokens": 6701, "total_tokens": 13115, "prompt_tokens_details": {"cached_tokens": 768}, "completion_tokens_details": {"reasoning_tokens": 5350}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0048698, "allowance": 0.00292188, "tokens": {"input": 5646, "output": 6701, "reasoning": 5350, "cache_read": 768, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from src.log import emit


def solve(data: dict) -> dict:
    balances = dict(data.get("accounts", {}))
    payments = data.get("payments", [])

    seen_status = {}
    results = []

    for payment in payments:
        payment_id = payment["id"]
        source = payment["from"]
        target = payment["to"]
        amount = payment["amount"]

        if payment_id in seen_status:
            original_status = seen_status[payment_id]
            result = {
                "id": payment_id,
                "status": "duplicate",
                "reason": None,
            }
            results.append(result)

            emit(
                "M-APP",
                "APP.PAYMENT.RESULT",
                "c-1",
                level="INFO",
                req=["REQ-0001"],
                detail={
                    "payment_id": payment_id,
                    "seen_before": True,
                    "original_status": original_status,
                    "amount": amount,
                    "missing_account": False,
                    "accounts_exist": True,
                    "over_limit": False,
                    "funds_ok": False,
                    "exact_funds": False,
                    "status": "duplicate",
                    "reason": None,
                    "balance_changed": False,
                },
            )
            continue

        missing_account = source not in balances or target not in balances
        accounts_exist = not missing_account
        over_limit = amount > 1000

        funds_ok = False
        exact_funds = False
        if accounts_exist:
            source_balance = balances[source]
            funds_ok = source_balance >= amount
            exact_funds = source_balance == amount

        status = None
        reason = None
        balance_changed = False

        if missing_account:
            status = "rejected"
            reason = "no_account"
        elif over_limit:
            status = "rejected"
            reason = "limit"
        elif not funds_ok:
            status = "rejected"
            reason = "funds"
        else:
            status = "done"
            reason = None

            source_before = balances[source]
            balances[source] = source_before - amount
            balances[target] = balances[target] + amount

            balance_changed = amount != 0 and source != target

            if balance_changed:
                emit(
                    "M-APP",
                    "APP.BALANCE.CHANGED",
                    "c-1",
                    level="INFO",
                    req=["REQ-0004"],
                    detail={
                        "payment_id": payment_id,
                        "account": source,
                        "delta": -amount,
                        "balance_after": balances[source],
                        "payment_status": "done",
                    },
                )
                emit(
                    "M-APP",
                    "APP.BALANCE.CHANGED",
                    "c-1",
                    level="INFO",
                    req=["REQ-0004"],
                    detail={
                        "payment_id": payment_id,
                        "account": target,
                        "delta": amount,
                        "balance_after": balances[target],
                        "payment_status": "done",
                    },
                )

        seen_status[payment_id] = status
        result = {
            "id": payment_id,
            "status": status,
            "reason": reason,
        }
        results.append(result)

        if status == "rejected" and reason == "no_account":
            reqs = ["REQ-0002", "REQ-0005"]
        elif status == "rejected" and reason == "limit":
            reqs = ["REQ-0003", "REQ-0005"]
        elif status == "rejected" and reason == "funds":
            reqs = ["REQ-0004", "REQ-0005"]
        else:
            reqs = ["REQ-0003", "REQ-0004"]

        emit(
            "M-APP",
            "APP.PAYMENT.RESULT",
            "c-1",
            level="INFO",
            req=reqs,
            detail={
                "payment_id": payment_id,
                "seen_before": False,
                "original_status": None,
                "amount": amount,
                "missing_account": missing_account,
                "accounts_exist": accounts_exist,
                "over_limit": over_limit,
                "funds_ok": funds_ok,
                "exact_funds": exact_funds,
                "status": status,
                "reason": reason,
                "balance_changed": balance_changed,
            },
        )

    return {
        "balances": balances,
        "results": results,
    }
>>>
<<<FILE scenario.json
[
  {
    "accounts": {"A": 100.0, "B": 0},
    "payments": [
      {"id": "p1", "from": "A", "to": "B", "amount": 10.5},
      {"id": "p1", "from": "A", "to": "B", "amount": 10.5}
    ]
  },
  {
    "accounts": {"A": 10.0, "B": 0},
    "payments": [
      {"id": "p2", "from": "A", "to": "B", "amount": 20.0},
      {"id": "p2", "from": "A", "to": "B", "amount": 5.0}
    ]
  },
  {
    "accounts": {"A": 100.0},
    "payments": [
      {"id": "p3", "from": "X", "to": "A", "amount": 1500.0}
    ]
  },
  {
    "accounts": {"A": 100.0, "B": 0},
    "payments": [
      {"id": "p4", "from": "A", "to": "B", "amount": 1500.0}
    ]
  },
  {
    "accounts": {"A": 1000.0, "B": 0},
    "payments": [
      {"id": "p5", "from": "A", "to": "B", "amount": 1000.0}
    ]
  }
]
>>>

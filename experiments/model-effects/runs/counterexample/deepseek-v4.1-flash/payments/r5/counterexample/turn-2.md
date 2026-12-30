<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 5092, "completion_tokens": 6327, "total_tokens": 11419, "prompt_tokens_details": {"cached_tokens": 768}, "completion_tokens_details": {"reasoning_tokens": 4858}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0044471, "allowance": 0.00266826, "tokens": {"input": 4324, "output": 6327, "reasoning": 4858, "cache_read": 768, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from src.log import emit


def solve(data: dict) -> dict:
    accounts = data.get("accounts", {})
    balances = dict(accounts)
    payments = data.get("payments", [])

    results = []
    seen_ids = set()
    first_status = {}

    for payment in payments:
        payment_id = payment.get("id")
        source = payment.get("from")
        target = payment.get("to")
        amount = payment.get("amount")

        if payment_id in seen_ids:
            original_status = first_status.get(payment_id)
            detail = {
                "id": payment_id,
                "original_status": original_status,
                "status": "duplicate",
                "reason": None,
                "balance_changed": False,
                "duplicate": True,
            }
            emit(
                "M-APP",
                "APP.DUPLICATE",
                "c-1",
                level="INFO",
                req=["REQ-0001"],
                detail=detail,
            )
            results.append(
                {"id": payment_id, "status": "duplicate", "reason": None}
            )
            continue

        seen_ids.add(payment_id)

        accounts_found = source in balances and target in balances

        if not accounts_found:
            detail = {
                "id": payment_id,
                "accounts_found": False,
                "amount": amount,
                "status": "rejected",
                "reason": "no_account",
                "balance_changed": False,
                "duplicate": False,
            }
            emit(
                "M-APP",
                "APP.REJECTED",
                "c-1",
                level="INFO",
                req=["REQ-0002", "REQ-0005"],
                detail=detail,
            )
            first_status[payment_id] = "rejected"
            results.append(
                {
                    "id": payment_id,
                    "status": "rejected",
                    "reason": "no_account",
                }
            )
            continue

        if amount > 1000:
            detail = {
                "id": payment_id,
                "accounts_found": True,
                "amount": amount,
                "sufficient_funds": balances[source] >= amount,
                "amount_equals_balance": balances[source] == amount,
                "status": "rejected",
                "reason": "limit",
                "balance_changed": False,
                "duplicate": False,
            }
            emit(
                "M-APP",
                "APP.REJECTED",
                "c-1",
                level="INFO",
                req=["REQ-0003", "REQ-0005"],
                detail=detail,
            )
            first_status[payment_id] = "rejected"
            results.append(
                {
                    "id": payment_id,
                    "status": "rejected",
                    "reason": "limit",
                }
            )
            continue

        source_before = balances[source]
        sufficient_funds = source_before >= amount
        amount_equals_balance = source_before == amount

        if not sufficient_funds:
            detail = {
                "id": payment_id,
                "accounts_found": True,
                "amount": amount,
                "sufficient_funds": False,
                "amount_equals_balance": False,
                "status": "rejected",
                "reason": "funds",
                "balance_changed": False,
                "duplicate": False,
            }
            emit(
                "M-APP",
                "APP.REJECTED",
                "c-1",
                level="INFO",
                req=["REQ-0004", "REQ-0005"],
                detail=detail,
            )
            first_status[payment_id] = "rejected"
            results.append(
                {
                    "id": payment_id,
                    "status": "rejected",
                    "reason": "funds",
                }
            )
            continue

        balances[source] = source_before - amount
        balances[target] = balances[target] + amount

        done_detail = {
            "id": payment_id,
            "accounts_found": True,
            "sufficient_funds": True,
            "amount": amount,
            "amount_equals_balance": amount_equals_balance,
            "status": "done",
            "reason": None,
            "balanсe_changed": True,
            "duplicate": False,
        }
        emit(
            "M-APP",
            "APP.DONE",
            "c-1",
            level="INFO",
            req=["REQ-0003", "REQ-0004"],
            detail=done_detail,
        )

        changed_detail = {
            "id": payment_id,
            "payment_status": "done",
            "accounts_found": True,
            "sufficient_funds": True,
            "amount": amount,
            "amount_equals_balance": amount_equals_balance,
            "from_after": balances[source],
            "to_after": balances[target],
            "duplicate": False,
        }
        emit(
            "M-APP",
            "APP.CHANGED",
            "c-1",
            level="INFO",
            req=["REQ-0004"],
            detail=changed_detail,
        )

        first_status[payment_id] = "done"
        results.append(
            {"id": payment_id, "status": "done", "reason": None}
        )

    return {"balances": balances, "results": results}
>>>
<<<FILE scenario.json
[
  {
    "accounts": {"A": 100.0, "B": 0},
    "payments": [
      {"id": "no-account-1", "from": "X", "to": "B", "amount": 10.0},
      {"id": "no-account-1", "from": "X", "to": "B", "amount": 10.0}
    ]
  },
  {
    "accounts": {"A": 5000.0, "B": 0},
    "payments": [
      {"id": "over-limit-1", "from": "A", "to": "B", "amount": 1500.0}
    ]
  },
  {
    "accounts": {"A": 20.0, "B": 0},
    "payments": [
      {"id": "no-funds-1", "from": "A", "to": "B", "amount": 30.0}
    ]
  },
  {
    "accounts": {"A": 1000.0, "B": 0},
    "payments": [
      {"id": "exact-limit-and-balance-1", "from": "A", "to": "B", "amount": 1000.0}
    ]
  }
]
>>>

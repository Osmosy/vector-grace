<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 4051, "completion_tokens": 7845, "total_tokens": 11896, "prompt_tokens_details": {"cached_tokens": 768}, "completion_tokens_details": {"reasoning_tokens": 6027}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00520175, "allowance": 0.00312105, "tokens": {"input": 3283, "output": 7845, "reasoning": 6027, "cache_read": 768, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from src.log import emit


def solve(data: dict) -> dict:
    source_accounts = data.get("accounts", {})
    balances = dict(source_accounts)
    payments = data.get("payments", [])

    seen = {}
    results = []

    for index, payment in enumerate(payments):
        payment_id = payment.get("id")
        source = payment.get("from")
        destination = payment.get("to")
        amount = payment.get("amount")
        correlation_id = f"c-{index + 1}"

        if payment_id in seen:
            previous_status = seen[payment_id]
            detail = {
                "payment_id": payment_id,
                "amount": amount,
                "is_duplicate": True,
                "previous_status": previous_status,
                "status": "duplicate",
                "reason": None,
                "balance_changes": 0,
            }
            emit(
                "M-APP",
                "APP.PAYMENT_OUTCOME",
                correlation_id,
                level="INFO",
                req=["REQ-0001"],
                detail=detail,
            )
            results.append({
                "id": payment_id,
                "status": "duplicate",
                "reason": None,
            })
            continue

        source_exists = source in balances
        destination_exists = destination in balances
        account_exists = source_exists and destination_exists
        limit_exceeded = amount > 1000
        insufficient_funds = (
            not source_exists or balances[source] < amount
        )
        funds_sufficient = not insufficient_funds

        if not account_exists:
            missing_account = "from" if not source_exists else "to"
            detail = {
                "payment_id": payment_id,
                "amount": amount,
                "is_duplicate": False,
                "account_exists": False,
                "missing_account": missing_account,
                "limit_exceeded": limit_exceeded,
                "insufficient_funds": insufficient_funds,
                "funds_sufficient": funds_sufficient,
                "status": "rejected",
                "reason": "no_account",
                "balance_changes": 0,
            }
            emit(
                "M-APP",
                "APP.PAYMENT_OUTCOME",
                correlation_id,
                level="INFO",
                req=["REQ-0002", "REQ-0005"],
                detail=detail,
            )
            results.append({
                "id": payment_id,
                "status": "rejected",
                "reason": "no_account",
            })
            seen[payment_id] = "rejected"
            continue

        if limit_exceeded:
            detail = {
                "payment_id": payment_id,
                "amount": amount,
                "is_duplicate": False,
                "account_exists": True,
                "limit_exceeded": True,
                "insufficient_funds": insufficient_funds,
                "funds_sufficient": funds_sufficient,
                "status": "rejected",
                "reason": "limit",
                "balance_changes": 0,
            }
            emit(
                "M-APP",
                "APP.PAYMENT_OUTCOME",
                correlation_id,
                level="INFO",
                req=["REQ-0003", "REQ-0005"],
                detail=detail,
            )
            results.append({
                "id": payment_id,
                "status": "rejected",
                "reason": "limit",
            })
            seen[payment_id] = "rejected"
            continue

        if insufficient_funds:
            detail = {
                "payment_id": payment_id,
                "amount": amount,
                "is_duplicate": False,
                "account_exists": True,
                "limit_exceeded": False,
                "insufficient_funds": True,
                "funds_sufficient": False,
                "status": "rejected",
                "reason": "funds",
                "balance_changes": 0,
            }
            emit(
                "M-APP",
                "APP.PAYMENT_OUTCOME",
                correlation_id,
                level="INFO",
                req=["REQ-0004", "REQ-0005"],
                detail=detail,
            )
            results.append({
                "id": payment_id,
                "status": "rejected",
                "reason": "funds",
            })
            seen[payment_id] = "rejected"
            continue

        balances[source] = balances[source] - amount
        emit(
            "M-APP",
            "APP.BALANCE_CHANGED",
            correlation_id,
            level="INFO",
            req=["REQ-0004", "REQ-0005"],
            detail={
                "payment_id": payment_id,
                "payment_status": "done",
                "account": source,
                "direction": "debit",
                "amount": amount,
                "balance_after": balances[source],
                "spent_everything": balances[source] == 0,
            },
        )

        balances[destination] = balances[destination] + amount
        emit(
            "M-APP",
            "APP.BALANCE_CHANGED",
            correlation_id,
            level="INFO",
            req=["REQ-0004", "REQ-0005"],
            detail={
                "payment_id": payment_id,
                "payment_status": "done",
                "account": destination,
                "direction": "credit",
                "amount": amount,
                "balance_after": balances[destination],
                "spent_everything": False,
            },
        )

        detail = {
            "payment_id": payment_id,
            "amount": amount,
            "is_duplicate": False,
            "account_exists": True,
            "limit_exceeded": False,
            "insufficient_funds": False,
            "funds_sufficient": True,
            "status": "done",
            "reason": None,
            "balance_changes": 2,
        }
        emit(
            "M-APP",
            "APP.PAYMENT_OUTCOME",
            correlation_id,
            level="INFO",
            req=["REQ-0003", "REQ-0004", "REQ-0005"],
            detail=detail,
        )
        results.append({
            "id": payment_id,
            "status": "done",
            "reason": None,
        })
        seen[payment_id] = "done"

    return {
        "balances": balances,
        "results": results,
    }
>>>
<<<FILE scenario.json
[
  {
    "accounts": {
      "A": 100.0,
      "B": 0
    },
    "payments": [
      {
        "id": "p1",
        "from": "A",
        "to": "B",
        "amount": 10.5
      },
      {
        "id": "p1",
        "from": "A",
        "to": "B",
        "amount": 10.5
      },
      {
        "id": "p2",
        "from": "A",
        "to": "C",
        "amount": 1.0
      },
      {
        "id": "p2",
        "from": "A",
        "to": "C",
        "amount": 1.0
      }
    ]
  },
  {
    "accounts": {
      "B": 0
    },
    "payments": [
      {
        "id": "p3",
        "from": "Z",
        "to": "B",
        "amount": 1500
      }
    ]
  },
  {
    "accounts": {
      "A": 100,
      "B": 0
    },
    "payments": [
      {
        "id": "p4",
        "from": "A",
        "to": "B",
        "amount": 1500
      }
    ]
  },
  {
    "accounts": {
      "A": 100,
      "B": 0
    },
    "payments": [
      {
        "id": "p5",
        "from": "A",
        "to": "B",
        "amount": 500
      }
    ]
  },
  {
    "accounts": {
      "A": 1000,
      "B": 0
    },
    "payments": [
      {
        "id": "p6",
        "from": "A",
        "to": "B",
        "amount": 1000
      }
    ]
  }
]
>>>

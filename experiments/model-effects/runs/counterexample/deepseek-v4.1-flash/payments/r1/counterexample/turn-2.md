<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 8583, "completion_tokens": 10423, "total_tokens": 19006, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 896, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 8887, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00740954, "allowance": 0.00444572, "tokens": {"input": 7687, "output": 10423, "reasoning": 8887, "cache_read": 896, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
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
>>>
<<<FILE scenario.json
[
  {
    "accounts": {"A": 2000.0, "B": 0},
    "payments": [
      {"id": "p-done-dup", "from": "A", "to": "B", "amount": 100.0},
      {"id": "p-done-dup", "from": "A", "to": "B", "amount": 100.0}
    ]
  },
  {
    "accounts": {"A": 50.0, "B": 0},
    "payments": [
      {"id": "p-rej-dup", "from": "A", "to": "B", "amount": 100.0},
      {"id": "p-rej-dup", "from": "A", "to": "B", "amount": 100.0}
    ]
  },
  {
    "accounts": {"A": 100.0, "B": 0},
    "payments": [
      {"id": "p-missing-from", "from": "X", "to": "B", "amount": 10.0}
    ]
  },
  {
    "accounts": {"A": 100.0, "B": 0},
    "payments": [
      {"id": "p-missing-to", "from": "A", "to": "X", "amount": 10.0}
    ]
  },
  {
    "accounts": {"A": 100.0, "B": 0},
    "payments": [
      {"id": "p-priority", "from": "A", "to": "X", "amount": 1500.0}
    ]
  },
  {
    "accounts": {"A": 2000.0, "B": 0},
    "payments": [
      {"id": "p-1000", "from": "A", "to": "B", "amount": 1000.0}
    ]
  },
  {
    "accounts": {"A": 5000.0, "B": 0},
    "payments": [
      {"id": "p-over", "from": "A", "to": "B", "amount": 1001.0}
    ]
  },
  {
    "accounts": {"A": 100.0, "B": 0},
    "payments": [
      {"id": "p-over-short", "from": "A", "to": "B", "amount": 1500.0}
    ]
  },
  {
    "accounts": {"A": 500.0, "B": 0},
    "payments": [
      {"id": "p-exact", "from": "A", "to": "B", "amount": 500.0}
    ]
  }
]
>>>

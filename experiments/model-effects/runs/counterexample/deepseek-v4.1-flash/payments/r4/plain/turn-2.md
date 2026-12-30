<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 4032, "completion_tokens": 8895, "total_tokens": 12927, "prompt_tokens_details": {"cached_tokens": 768}, "completion_tokens_details": {"reasoning_tokens": 7532}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0058289, "allowance": 0.00349734, "tokens": {"input": 3264, "output": 8895, "reasoning": 7532, "cache_read": 768, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from src.log import emit


def solve(data: dict) -> dict:
    balances = dict(data.get("accounts", {}))
    payments = data.get("payments", [])
    results = []
    seen = {}

    for payment in payments:
        pid = payment.get("id")
        source = payment.get("from")
        target = payment.get("to")
        amount = payment.get("amount")

        if pid in seen:
            previous = seen[pid]
            detail = {
                "id": pid,
                "status": "duplicate",
                "reason": None,
                "previous_status": previous["status"],
                "previous_reason": previous["reason"],
                "source_delta": 0,
                "target_delta": 0,
                "amount": amount,
                "accounts_exist": source in balances and target in balances,
            }
            emit(
                "M-APP",
                "APP.PAYMENT.RESULT",
                "c-1",
                level="INFO",
                req=["REQ-0001"],
                detail=detail,
            )
            results.append({"id": pid, "status": "duplicate", "reason": None})
            continue

        source_exists = source in balances
        target_exists = target in balances
        accounts_exist = source_exists and target_exists

        missing_side = None
        if not accounts_exist:
            if not source_exists and not target_exists:
                missing_side = "both"
            elif not source_exists:
                missing_side = "from"
            else:
                missing_side = "to"

        status = "rejected"
        reason = None
        source_delta = 0
        target_delta = 0
        funds_sufficient = False
        shortfall = 0
        exact_balance = False
        source_balance_after = balances[source] if source_exists else None

        if not accounts_exist:
            reason = "no_account"
        else:
            available = balances[source]
            funds_sufficient = amount <= available
            shortfall = max(0, amount - available)
            exact_balance = amount == available

            if amount > 1000:
                reason = "limit"
            elif amount > available:
                reason = "funds"
                funds_sufficient = False
                shortfall = amount - available
                exact_balance = False
            else:
                status = "done"
                reason = None
                funds_sufficient = True
                shortfall = 0
                balances[source] = available - amount
                balances[target] = balances[target] + amount
                source_delta = -amount
                target_delta = amount
                source_balance_after = balances[source]

        if reason == "no_account":
            req = ["REQ-0002", "REQ-0005"]
        elif reason == "limit":
            req = ["REQ-0003", "REQ-0005"]
        elif reason == "funds":
            req = ["REQ-0004", "REQ-0005"]
        else:
            req = ["REQ-0003", "REQ-0004"]

        detail = {
            "id": pid,
            "status": status,
            "reason": reason,
            "amount": amount,
            "accounts_exist": accounts_exist,
            "missing_side": missing_side,
            "funds_sufficient": funds_sufficient,
            "shortfall": shortfall,
            "exact_balance": exact_balance,
            "source_delta": source_delta,
            "target_delta": target_delta,
            "source_balance_after": source_balance_after,
        }
        emit(
            "M-APP",
            "APP.PAYMENT.RESULT",
            "c-1",
            level="INFO",
            req=req,
            detail=detail,
        )

        seen[pid] = {"status": status, "reason": reason}
        results.append({"id": pid, "status": status, "reason": reason})

        if status == "done":
            emit(
                "M-APP",
                "APP.BALANCE.CHANGED",
                "c-1",
                level="INFO",
                req=["REQ-0005"],
                detail={
                    "payment_outcome": "done",
                    "id": pid,
                    "from": source,
                    "to": target,
                    "amount": amount,
                    "source_balance_after": balances[source],
                    "target_balance_after": balances[target],
                },
            )

    return {"balances": balances, "results": results}
>>>
<<<FILE scenario.json
[
  {
    "accounts": {
      "A": 100.0,
      "B": 0.0
    },
    "payments": [
      {
        "id": "p-limit-first",
        "from": "A",
        "to": "B",
        "amount": 1500
      },
      {
        "id": "p-limit-first",
        "from": "A",
        "to": "B",
        "amount": 10
      },
      {
        "id": "p-no-from",
        "from": "X",
        "to": "B",
        "amount": 10
      },
      {
        "id": "p-no-to",
        "from": "A",
        "to": "Y",
        "amount": 10
      },
      {
        "id": "p-limit-priority",
        "from": "A",
        "to": "B",
        "amount": 1500
      },
      {
        "id": "p-funds",
        "from": "A",
        "to": "B",
        "amount": 200
      },
      {
        "id": "p-exact-100",
        "from": "A",
        "to": "B",
        "amount": 100
      }
    ]
  },
  {
    "accounts": {
      "C": 1000.0,
      "D": 0.0
    },
    "payments": [
      {
        "id": "p-exact-1000",
        "from": "C",
        "to": "D",
        "amount": 1000
      }
    ]
  }
]
>>>

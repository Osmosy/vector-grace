<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 3891, "completion_tokens": 7063, "total_tokens": 10954, "prompt_tokens_details": {"cached_tokens": 768}, "completion_tokens_details": {"reasoning_tokens": 5800}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00470855, "allowance": 0.00282513, "tokens": {"input": 3123, "output": 7063, "reasoning": 5800, "cache_read": 768, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from src.log import emit

_MAX_AMOUNT = 1000.0
_RESULT_REQS = [
    "REQ-0001",
    "REQ-0002",
    "REQ-0003",
    "REQ-0004",
    "REQ-0005",
]
_BALANCE_REQS = ["REQ-0003", "REQ-0004", "REQ-0005"]


def solve(data: dict) -> dict:
    balances = dict(data.get("accounts", {}))
    payments = data.get("payments", [])
    results = []
    seen = {}

    for payment in payments:
        payment_id = payment.get("id")
        from_account = payment.get("from")
        to_account = payment.get("to")
        amount = payment.get("amount")

        accounts_exist = (
            from_account in balances and to_account in balances
        )

        if accounts_exist:
            available = balances[from_account]
            sufficient_funds = available >= amount
            exact_funds = available == amount
        else:
            sufficient_funds = False
            exact_funds = False

        is_duplicate = payment_id in seen
        debit_after = None
        credit_after = None

        if is_duplicate:
            outcome = "duplicate"
            reason = None
            original_outcome = seen[payment_id]
            balance_changed = False
        else:
            original_outcome = None

            if not accounts_exist:
                outcome = "rejected"
                reason = "no_account"
            elif amount > _MAX_AMOUNT:
                outcome = "rejected"
                reason = "limit"
            elif not sufficient_funds:
                outcome = "rejected"
                reason = "funds"
            else:
                outcome = "done"
                reason = None

            seen[payment_id] = outcome

            if outcome == "done":
                old_from = balances[from_account]
                old_to = balances[to_account]

                if from_account == to_account:
                    debit_after = old_from - amount
                    credit_after = old_to
                    balances[from_account] = old_from
                else:
                    balances[from_account] = old_from - amount
                    balances[to_account] = old_to + amount
                    debit_after = balances[from_account]
                    credit_after = balances[to_account]

                balance_changed = (
                    from_account != to_account and amount != 0
                )
            else:
                balance_changed = False

        results.append(
            {
                "id": payment_id,
                "status": outcome,
                "reason": reason,
            }
        )

        emit(
            "M-APP",
            "APP.PAYMENT_RESULT",
            "c-1",
            level="INFO",
            req=_RESULT_REQS,
            detail={
                "payment_id": payment_id,
                "is_duplicate": is_duplicate,
                "original_outcome": original_outcome,
                "accounts_exist": accounts_exist,
                "amount": amount,
                "sufficient_funds": sufficient_funds,
                "exact_funds": exact_funds,
                "outcome": outcome,
                "reason": reason,
                "balance_changed": balance_changed,
            },
        )

        if outcome == "done":
            emit(
                "M-APP",
                "APP.BALANCE_APPLIED",
                "c-1",
                level="INFO",
                req=_BALANCE_REQS,
                detail={
                    "payment_id": payment_id,
                    "is_duplicate": False,
                    "accounts_exist": True,
                    "amount": amount,
                    "sufficient_funds": True,
                    "exact_funds": exact_funds,
                    "payment_outcome": "done",
                    "side": "debit",
                    "balance_after": debit_after,
                },
            )
            emit(
                "M-APP",
                "APP.BALANCE_APPLIED",
                "c-1",
                level="INFO",
                req=_BALANCE_REQS,
                detail={
                    "payment_id": payment_id,
                    "is_duplicate": False,
                    "accounts_exist": True,
                    "amount": amount,
                    "sufficient_funds": True,
                    "exact_funds": exact_funds,
                    "payment_outcome": "done",
                    "side": "credit",
                    "balance_after": credit_after,
                },
            )

    return {"balances": balances, "results": results}
>>>
<<<FILE scenario.json
[
  {
    "accounts": {
      "A": 2000.0,
      "B": 0.0,
      "L": 50.0,
      "E": 50.0
    },
    "payments": [
      {
        "id": "p-limit",
        "from": "L",
        "to": "B",
        "amount": 1500.0
      },
      {
        "id": "p-funds",
        "from": "L",
        "to": "B",
        "amount": 100.0
      },
      {
        "id": "p-limit",
        "from": "A",
        "to": "B",
        "amount": 10.0
      },
      {
        "id": "p-noacc",
        "from": "Ghost",
        "to": "B",
        "amount": 10.0
      },
      {
        "id": "p-1000",
        "from": "A",
        "to": "B",
        "amount": 1000.0
      },
      {
        "id": "p-exact",
        "from": "E",
        "to": "B",
        "amount": 50.0
      }
    ]
  }
]
>>>

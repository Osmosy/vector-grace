<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 3676, "completion_tokens": 8428, "total_tokens": 12104, "prompt_tokens_details": {"cached_tokens": 768}, "completion_tokens_details": {"reasoning_tokens": 6955}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0054953, "allowance": 0.00329718, "tokens": {"input": 2908, "output": 8428, "reasoning": 6955, "cache_read": 768, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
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
>>>
<<<FILE scenario.json
[
  {
    "accounts": {
      "A": 3000.0,
      "B": 0.0,
      "C": 500.0,
      "E": 100.0
    },
    "payments": [
      {
        "id": "eq-limit",
        "from": "A",
        "to": "B",
        "amount": 1000
      },
      {
        "id": "exact-zero",
        "from": "C",
        "to": "B",
        "amount": 500
      },
      {
        "id": "over-limit",
        "from": "A",
        "to": "B",
        "amount": 1000.01
      },
      {
        "id": "underfunded",
        "from": "E",
        "to": "B",
        "amount": 200
      },
      {
        "id": "over-limit-and-underfunded",
        "from": "E",
        "to": "B",
        "amount": 1500
      },
      {
        "id": "missing-source",
        "from": "X",
        "to": "A",
        "amount": 50
      },
      {
        "id": "missing-target",
        "from": "A",
        "to": "Z",
        "amount": 50
      },
      {
        "id": "missing-and-overlimit",
        "from": "X",
        "to": "A",
        "amount": 2000
      }
    ]
  },
  {
    "accounts": {
      "A": 100.0,
      "B": 0.0
    },
    "payments": [
      {
        "id": "dup-rej",
        "from": "A",
        "to": "B",
        "amount": 200
      },
      {
        "id": "dup-rej",
        "from": "X",
        "to": "B",
        "amount": 2000
      },
      {
        "id": "dup-done",
        "from": "A",
        "to": "B",
        "amount": 50
      },
      {
        "id": "dup-done",
        "from": "X",
        "to": "B",
        "amount": 2000
      }
    ]
  }
]
>>>

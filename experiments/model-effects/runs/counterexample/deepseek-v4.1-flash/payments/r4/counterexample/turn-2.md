<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 4993, "completion_tokens": 5619, "total_tokens": 10612, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 768, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 4739, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00400745, "allowance": 0.00240447, "tokens": {"input": 4225, "output": 5619, "reasoning": 4739, "cache_read": 768, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from src.log import emit


def solve(data: dict) -> dict:
    balances = dict(data.get("accounts") or {})
    payments = list(data.get("payments") or [])
    results = []
    seen_status = {}

    for payment in payments:
        pid = payment.get("id")
        source = payment.get("from")
        target = payment.get("to")
        amount = payment.get("amount", 0)

        accounts_exist = source in balances and target in balances
        funds_enough = accounts_exist and balances[source] >= amount

        if pid in seen_status:
            prior_status = seen_status[pid]
            result = {"id": pid, "status": "duplicate", "reason": None}
            results.append(result)

            emit(
                "M-APP",
                "APP.PAYMENT_RESULT",
                "c-1",
                level="INFO",
                req=["REQ-0001"],
                detail={
                    "id": pid,
                    "amount": amount,
                    "accounts_exist": accounts_exist,
                    "duplicate": True,
                    "funds_enough": funds_enough,
                    "status": "duplicate",
                    "reason": None,
                    "prior_status": prior_status,
                },
            )
            continue

        if not accounts_exist:
            status = "rejected"
            reason = "no_account"
        elif amount > 1000:
            status = "rejected"
            reason = "limit"
        elif not funds_enough:
            status = "rejected"
            reason = "funds"
        else:
            status = "done"
            reason = None

        seen_status[pid] = status
        result = {"id": pid, "status": status, "reason": reason}
        results.append(result)

        emit(
            "M-APP",
            "APP.PAYMENT_RESULT",
            "c-1",
            level="INFO",
            req=["REQ-0001", "REQ-0002", "REQ-0003", "REQ-0004", "REQ-0005"],
            detail={
                "id": pid,
                "amount": amount,
                "accounts_exist": accounts_exist,
                "duplicate": False,
                "funds_enough": funds_enough,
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
                req=["REQ-0004", "REQ-0005"],
                detail={
                    "id": pid,
                    "amount": amount,
                    "duplicate": False,
                    "payment_status": "done",
                    "source_after": balances[source],
                    "destination_after": balances[target],
                },
            )

    return {"balances": balances, "results": results}
>>>
<<<FILE scenario.json
[
  {
    "accounts": {
      "A": 1000,
      "B": 0,
      "Z": 0
    },
    "payments": [
      {
        "id": "p1",
        "from": "Z",
        "to": "B",
        "amount": 10
      },
      {
        "id": "p1",
        "from": "A",
        "to": "B",
        "amount": 10
      },
      {
        "id": "p2",
        "from": "MISSING",
        "to": "B",
        "amount": 2000
      },
      {
        "id": "p3",
        "from": "A",
        "to": "B",
        "amount": 1500
      },
      {
        "id": "p4",
        "from": "A",
        "to": "B",
        "amount": 1000
      }
    ]
  }
]
>>>

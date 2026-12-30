<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 5596, "completion_tokens": 13680, "total_tokens": 19276, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 768, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 12107, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0089345, "allowance": 0.0053607, "tokens": {"input": 4828, "output": 13680, "reasoning": 12107, "cache_read": 768, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from decimal import Decimal
from src.log import emit

_LIMIT = Decimal("1000")


def _to_decimal(value):
    if isinstance(value, Decimal):
        return value
    return Decimal(str(value))


def _to_number(value):
    if value == value.to_integral_value():
        return int(value)
    return float(value)


def _add_reqs(target, *reqs):
    for req in reqs:
        if req not in target:
            target.append(req)


def solve(data: dict) -> dict:
    balances = {
        account: _to_decimal(balance)
        for account, balance in data.get("accounts", {}).items()
    }

    seen_ids = set()
    results = []
    rejected_count = 0

    for index, payment in enumerate(data.get("payments", []), start=1):
        payment_id = payment.get("id")
        source = payment.get("from")
        target = payment.get("to")
        amount = _to_decimal(payment.get("amount", 0))

        source_before = balances.get(source)
        status = None
        reason = None

        if payment_id in seen_ids:
            status = "duplicate"
            reason = None
        else:
            seen_ids.add(payment_id)

            if source not in balances or target not in balances:
                status = "rejected"
                reason = "no_account"
            elif amount > _LIMIT:
                status = "rejected"
                reason = "limit"
            elif source_before < amount:
                status = "rejected"
                reason = "funds"
            else:
                status = "done"
                reason = None

        reqs = ["REQ-0001"]

        if status == "rejected":
            _add_reqs(reqs, "REQ-0005")
            if reason == "no_account":
                _add_reqs(reqs, "REQ-0002")
            elif reason == "limit":
                _add_reqs(reqs, "REQ-0003")
            elif reason == "funds":
                _add_reqs(reqs, "REQ-0004")
        elif status == "done":
            if amount == _LIMIT:
                _add_reqs(reqs, "REQ-0003")
            elif source_before is not None and amount == source_before:
                _add_reqs(reqs, "REQ-0004")
            if rejected_count > 0:
                _add_reqs(reqs, "REQ-0005")

        results.append({
            "id": payment_id,
            "status": status,
            "reason": reason,
        })

        emit(
            "M-APP",
            "APP.PAYMENT_RESULT",
            "c-1",
            level="INFO",
            req=reqs,
            detail={
                "index": index,
                "id": payment_id,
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
                req=list(reqs),
                detail={
                    "index": index,
                    "id": payment_id,
                    "from": source,
                    "to": target,
                    "amount": _to_number(amount),
                    "from_balance_after": _to_number(balances[source]),
                    "to_balance_after": _to_number(balances[target]),
                },
            )
        elif status == "rejected":
            rejected_count += 1

    return {
        "balances": {
            account: _to_number(balance)
            for account, balance in balances.items()
        },
        "results": results,
    }
>>>
<<<FILE scenario.json
[
  {
    "accounts": {"A": 100.0, "B": 0.0},
    "payments": [
      {"id": "p-dup-done", "from": "A", "to": "B", "amount": 10.0},
      {"id": "p-dup-done", "from": "A", "to": "B", "amount": 7.0}
    ]
  },
  {
    "accounts": {"A": 100.0, "B": 0.0},
    "payments": [
      {"id": "p-dup-rejected", "from": "A", "to": "B", "amount": 1001.0},
      {"id": "p-dup-rejected", "from": "A", "to": "B", "amount": 10.0}
    ]
  },
  {
    "accounts": {"A": 100.0, "B": 0.0},
    "payments": [
      {"id": "p-missing-from", "from": "MISSING", "to": "B", "amount": 10.0}
    ]
  },
  {
    "accounts": {"A": 100.0, "B": 0.0},
    "payments": [
      {"id": "p-missing-to", "from": "A", "to": "MISSING", "amount": 10.0}
    ]
  },
  {
    "accounts": {"A": 50.0, "B": 0.0},
    "payments": [
      {"id": "p-over-limit", "from": "A", "to": "B", "amount": 1000.01}
    ]
  },
  {
    "accounts": {"A": 1000.0, "B": 0.0},
    "payments": [
      {"id": "p-exact-limit", "from": "A", "to": "B", "amount": 1000.0}
    ]
  },
  {
    "accounts": {"A": 5.0, "B": 0.0},
    "payments": [
      {"id": "p-no-funds", "from": "A", "to": "B", "amount": 10.0}
    ]
  },
  {
    "accounts": {"A": 50.0, "B": 0.0},
    "payments": [
      {"id": "p-all-funds", "from": "A", "to": "B", "amount": 50.0}
    ]
  },
  {
    "accounts": {"A": 50.0, "B": 0.0},
    "payments": [
      {"id": "p-r5-no-account", "from": "MISSING", "to": "B", "amount": 10.0},
      {"id": "p-r5-limit", "from": "A", "to": "B", "amount": 1001.0},
      {"id": "p-r5-funds", "from": "A", "to": "B", "amount": 100.0},
      {"id": "p-r5-done", "from": "A", "to": "B", "amount": 10.0}
    ]
  }
]
>>>

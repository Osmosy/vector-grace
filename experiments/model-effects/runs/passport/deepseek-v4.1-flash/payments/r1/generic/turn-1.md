<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 532, "completion_tokens": 3392, "total_tokens": 3924, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 0, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 2918, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.002115, "allowance": 0.001269, "tokens": {"input": 532, "output": 3392, "reasoning": 2918, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from decimal import Decimal, localcontext


_MAX_PAYMENT = Decimal("1000")


def _as_decimal(value) -> Decimal:
    if isinstance(value, Decimal):
        return value
    return Decimal(str(value))


def _as_output_number(value: Decimal):
    result = float(value)
    return 0.0 if result == 0 else result


def solve(data: dict) -> dict:
    accounts = data.get("accounts", {}) or {}
    payments = data.get("payments", []) or []

    with localcontext() as ctx:
        ctx.prec = 60

        balances = {
            account: _as_decimal(balance)
            for account, balance in accounts.items()
        }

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
            destination = payment.get("to")

            if source not in balances or destination not in balances:
                results.append({
                    "id": payment_id,
                    "status": "rejected",
                    "reason": "no_account",
                })
                continue

            amount = _as_decimal(payment.get("amount"))

            if amount > _MAX_PAYMENT:
                results.append({
                    "id": payment_id,
                    "status": "rejected",
                    "reason": "limit",
                })
                continue

            if balances[source] < amount:
                results.append({
                    "id": payment_id,
                    "status": "rejected",
                    "reason": "funds",
                })
                continue

            balances[source] -= amount
            balances[destination] += amount

            results.append({
                "id": payment_id,
                "status": "done",
                "reason": None,
            })

        output_balances = {
            account: _as_output_number(balance)
            for account, balance in balances.items()
        }

    return {
        "balances": output_balances,
        "results": results,
    }
>>>


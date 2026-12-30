<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 7715, "completion_tokens": 13488, "total_tokens": 21203, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 5376, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 7117, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00845978, "allowance": 0.00507587, "tokens": {"input": 2339, "output": 13488, "reasoning": 7117, "cache_read": 5376, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Повтор уже обработанного id получает статус duplicate и не изменяет остатки.",
      "check": "test",
      "why_check": "В логе есть результат второй операции с тем же id со статусом duplicate и reason=null, при этом для второй операции отсутствует событие изменения баланса.",
      "expect": [
        {
          "match": {
            "event": "APP.PAYMENT_RESULT",
            "detail.id": "p-dup-done",
            "detail.status": "duplicate",
            "detail.reason": null
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.BALANCE_CHANGED",
            "detail.id": "p-dup-done",
            "detail.index": 2
          }
        }
      ],
      "counterexample": {
        "text": "Повторный платёж выполнен как обычный платёж и изменил остатки.",
        "log": [
          {
            "event": "APP.PAYMENT_RESULT",
            "detail": {
              "index": 1,
              "id": "p-dup-done",
              "status": "done",
              "reason": null
            }
          },
          {
            "event": "APP.BALANCE_CHANGED",
            "detail": {
              "index": 1,
              "id": "p-dup-done",
              "from": "A",
              "to": "B",
              "amount": 10.0,
              "from_balance_after": 90.0,
              "to_balance_after": 10.0
            }
          },
          {
            "event": "APP.PAYMENT_RESULT",
            "detail": {
              "index": 2,
              "id": "p-dup-done",
              "status": "done",
              "reason": null
            }
          },
          {
            "event": "APP.BALANCE_CHANGED",
            "detail": {
              "index": 2,
              "id": "p-dup-done",
              "from": "A",
              "to": "B",
              "amount": 7.0,
              "from_balance_after": 83.0,
              "to_balance_after": 17.0
            }
          }
        ]
      }
    },
    {
      "id": "C2",
      "text": "Повтор id, первый платёж с которым был отклонён, всё равно получает статус duplicate и не изменяет остатки.",
      "check": "test",
      "why_check": "Первая операция имеет статус rejected, а вторая с тем же id — duplicate и reason=null; для второй операции нет ни отказа, ни изменения баланса.",
      "expect": [
        {
          "match": {
            "event": "APP.PAYMENT_RESULT",
            "detail.id": "p-dup-rejected",
            "detail.index": 1,
            "detail.status": "rejected",
            "detail.reason": "limit"
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.PAYMENT_RESULT",
            "detail.id": "p-dup-rejected",
            "detail.index": 2,
            "detail.status": "duplicate",
            "detail.reason": null
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PAYMENT_RESULT",
            "detail.id": "p-dup-rejected",
            "detail.index": 2,
            "detail.status": {
              "ne": "duplicate"
            }
          }
        },
        {
          "none": {
            "event": "APP.BALANCE_CHANGED",
            "detail.id": "p-dup-rejected",
            "detail.index": 2
          }
        }
      ],
      "counterexample": {
        "text": "После отклонённого первого платежа повтор с тем же id снова отклонён, а не помечен как duplicate.",
        "log": [
          {
            "event": "APP.PAYMENT_RESULT",
            "detail": {
              "index": 1,
              "id": "p-dup-rejected",
              "status": "rejected",
              "reason": "limit"
            }
          },
          {
            "event": "APP.PAYMENT_RESULT",
            "detail": {
              "index": 2,
              "id": "p-dup-rejected",
              "status": "rejected",
              "reason": "limit"
            }
          }
        ]
      }
    }
  ],
  "REQ-0002": [
    {
      "id": "C1",
      "text": "Платёж с отсутствующим счётом-источником отклоняется с reason=no_account и не меняет остатки.",
      "check": "test",
      "why_check": "Для платежа с несуществующим from в логе есть rejected/no_account, нет изменения баланса и нет результата с другой причиной отказа для этого id.",
      "expect": [
        {
          "match": {
            "event": "APP.PAYMENT_RESULT",
            "detail.id": "p-missing-from",
            "detail.status": "rejected",
            "detail.reason": "no_account"
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.BALANCE_CHANGED",
            "detail.id": "p-missing-from"
          }
        },
        {
          "none": {
            "event": "APP.PAYMENT_RESULT",
            "detail.id": "p-missing-from",
            "detail.reason": {
              "ne": "no_account"
            }
          }
        }
      ],
      "counterexample": {
        "text": "Для отсутствующего счёта-источника выбрана причина limit вместо no_account.",
        "log": [
          {
            "event": "APP.PAYMENT_RESULT",
            "detail": {
              "index": 1,
              "id": "p-missing-from",
              "status": "rejected",
              "reason": "limit"
            }
          },
          {
            "event": "APP.PAYMENT_RESULT",
            "detail": {
              "index": 2,
              "id": "p-nearby-ok",
              "status": "done",
              "reason": null
            }
          },
          {
            "event": "APP.BALANCE_CHANGED",
            "detail": {
              "index": 2,
              "id": "p-nearby-ok",
              "from": "A",
              "to": "B",
              "amount": 1.0,
              "from_balance_after": 99.0,
              "to_balance_after": 1.0
            }
          }
        ]
      }
    },
    {
      "id": "C2",
      "text": "Платёж с отсутствующим счётом-получателем отклоняется с reason=no_account и не меняет остатки.",
      "check": "test",
      "why_check": "Для платежа с несуществующим to в логе есть rejected/no_account, нет изменения баланса и нет результата с другой причиной отказа для этого id.",
      "expect": [
        {
          "match": {
            "event": "APP.PAYMENT_RESULT",
            "detail.id": "p-missing-to",
            "detail.status": "rejected",
            "detail.reason": "no_account"
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.BALANCE_CHANGED",
            "detail.id": "p-missing-to"
          }
        },
        {
          "none": {
            "event": "APP.PAYMENT_RESULT",
            "detail.id": "p-missing-to",
            "detail.reason": {
              "ne": "no_account"
            }
          }
        }
      ],
      "counterexample": {
        "text": "Для отсутствующего счёта-получателя выбрана причина funds вместо no_account.",
        "log": [
          {
            "event": "APP.PAYMENT_RESULT",
            "detail": {
              "index": 1,
              "id": "p-missing-to",
              "status": "rejected",
              "reason": "funds"
            }
          },
          {
            "event": "APP.PAYMENT_RESULT",
            "detail": {
              "index": 2,
              "id": "p-nearby-ok",
              "status": "done",
              "reason": null
            }
          },
          {
            "event": "APP.BALANCE_CHANGED",
            "detail": {
              "index": 2,
              "id": "p-nearby-ok",
              "from": "A",
              "to": "B",
              "amount": 1.0,
              "from_balance_after": 99.0,
              "to_balance_after": 1.0
            }
          }
        ]
      }
    }
  ],
  "REQ-0003": [
    {
      "id": "C1",
      "text": "Платёж больше 1000 рублей отклоняется по limit, в том числе когда денег недостаточно.",
      "check": "test",
      "why_check": "Платёж на 1000.01 при недостаточном балансе получает rejected/limit, не изменяет остатки и не имеет другой причины отказа.",
      "expect": [
        {
          "match": {
            "event": "APP.PAYMENT_RESULT",
            "detail.id": "p-over-limit",
            "detail.status": "rejected",
            "detail.reason": "limit"
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.BALANCE_CHANGED",
            "detail.id": "p-over-limit"
          }
        },
        {
          "none": {
            "event": "APP.PAYMENT_RESULT",
            "detail.id": "p-over-limit",
            "detail.reason": {
              "ne": "limit"
            }
          }
        }
      ],
      "counterexample": {
        "text": "Превышение лимита отклонено с причиной funds вместо limit.",
        "log": [
          {
            "event": "APP.PAYMENT_RESULT",
            "detail": {
              "index": 1,
              "id": "p-over-limit",
              "status": "rejected",
              "reason": "funds"
            }
          },
          {
            "event": "APP.PAYMENT_RESULT",
            "detail": {
              "index": 2,
              "id": "p-exact-limit-nearby",
              "status": "done",
              "reason": null
            }
          },
          {
            "event": "APP.BALANCE_CHANGED",
            "detail": {
              "index": 2,
              "id": "p-exact-limit-nearby",
              "from": "A",
              "to": "B",
              "amount": 1000.0,
              "from_balance_after": 0.0,
              "to_balance_after": 1000.0
            }
          }
        ]
      }
    },
    {
      "id": "C2",
      "text": "Платёж ровно на 1000 рублей можно выполнить.",
      "check": "test",
      "why_check": "Платёж на 1000.0 получает статус done, для него есть событие изменения баланса, и он не отклоняется по limit.",
      "expect": [
        {
          "match": {
            "event": "APP.PAYMENT_RESULT",
            "detail.id": "p-exact-limit",
            "detail.status": "done",
            "detail.reason": null
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.BALANCE_CHANGED",
            "detail.id": "p-exact-limit",
            "detail.amount": 1000.0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PAYMENT_RESULT",
            "detail.id": "p-exact-limit",
            "detail.status": "rejected"
          }
        }
      ],
      "counterexample": {
        "text": "Платёж ровно на 1000 рублей ошибочно отклонён по limit.",
        "log": [
          {
            "event": "APP.PAYMENT_RESULT",
            "detail": {
              "index": 1,
              "id": "p-exact-limit",
              "status": "rejected",
              "reason": "limit"
            }
          },
          {
            "event": "APP.PAYMENT_RESULT",
            "detail": {
              "index": 2,
              "id": "p-over-limit-nearby",
              "status": "rejected",
              "reason": "limit"
            }
          }
        ]
      }
    }
  ],
  "REQ-0004": [
    {
      "id": "C1",
      "text": "При недостатке денег платёж отклоняется по funds и не меняет остатки.",
      "check": "test",
      "why_check": "Для платежа на сумму больше доступного баланса в логе есть rejected/funds, нет изменения баланса и нет другой причины отказа.",
      "expect": [
        {
          "match": {
            "event": "APP.PAYMENT_RESULT",
            "detail.id": "p-no-funds",
            "detail.status": "rejected",
            "detail.reason": "funds"
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.BALANCE_CHANGED",
            "detail.id": "p-no-funds"
          }
        },
        {
          "none": {
            "event": "APP.PAYMENT_RESULT",
            "detail.id": "p-no-funds",
            "detail.reason": {
              "ne": "funds"
            }
          }
        }
      ],
      "counterexample": {
        "text": "Платёж при недостатке средств выполнен и изменил остатки.",
        "log": [
          {
            "event": "APP.PAYMENT_RESULT",
            "detail": {
              "index": 1,
              "id": "p-no-funds",
              "status": "done",
              "reason": null
            }
          },
          {
            "event": "APP.BALANCE_CHANGED",
            "detail": {
              "index": 1,
              "id": "p-no-funds",
              "from": "A",
              "to": "B",
              "amount": 10.0,
              "from_balance_after": -5.0,
              "to_balance_after": 10.0
            }
          },
          {
            "event": "APP.PAYMENT_RESULT",
            "detail": {
              "index": 2,
              "id": "p-nearby-rejected",
              "status": "rejected",
              "reason": "funds"
            }
          }
        ]
      }
    },
    {
      "id": "C2",
      "text": "Списать весь остаток до нуля можно: платёж на весь баланс выполняется.",
      "check": "test",
      "why_check": "Платёж на сумму, равную балансу, получает done, а в событии изменения баланса остаток счёта-источника после операции равен нулю; отклонения нет.",
      "expect": [
        {
          "match": {
            "event": "APP.PAYMENT_RESULT",
            "detail.id": "p-all-funds",
            "detail.status": "done",
            "detail.reason": null
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.BALANCE_CHANGED",
            "detail.id": "p-all-funds",
            "detail.from_balance_after": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PAYMENT_RESULT",
            "detail.id": "p-all-funds",
            "detail.status": "rejected"
          }
        }
      ],
      "counterexample": {
        "text": "Платёж на весь остаток ошибочно отклонён по funds.",
        "log": [
          {
            "event": "APP.PAYMENT_RESULT",
            "detail": {
              "index": 1,
              "id": "p-all-funds",
              "status": "rejected",
              "reason": "funds"
            }
          },
          {
            "event": "APP.PAYMENT_RESULT",
            "detail": {
              "index": 2,
              "id": "p-nearby-done",
              "status": "done",
              "reason": null
            }
          },
          {
            "event": "APP.BALANCE_CHANGED",
            "detail": {
              "index": 2,
              "id": "p-nearby-done",
              "from": "A",
              "to": "B",
              "amount": 1.0,
              "from_balance_after": 9.0,
              "to_balance_after": 1.0
            }
          }
        ]
      }
    }
  ],
  "REQ-0005": [
    {
      "id": "C1",
      "text": "Ни один отклонённый платёж не изменяет остатки, тогда как успешный платёж в том же прогоне изменение баланса порождает.",
      "check": "test",
      "why_check": "В логе присутствуют отклонённые платежи всех трёх причин и нет BALANCE_CHANGED для их id; наличие BALANCE_CHANGED для следующего успешного платежа подтверждает, что механизм записи изменений работает.",
      "expect": [
        {
          "match": {
            "event": "APP.PAYMENT_RESULT",
            "detail.id": "p-r5-no-account",
            "detail.status": "rejected",
            "detail.reason": "no_account"
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.PAYMENT_RESULT",
            "detail.id": "p-r5-limit",
            "detail.status": "rejected",
            "detail.reason": "limit"
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.PAYMENT_RESULT",
            "detail.id": "p-r5-funds",
            "detail.status": "rejected",
            "detail.reason": "funds"
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.BALANCE_CHANGED",
            "detail.id": "p-r5-done"
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.BALANCE_CHANGED",
            "detail.id": {
              "in": [
                "p-r5-no-account",
                "p-r5-limit",
                "p-r5-funds"
              ]
            }
          }
        }
      ],
      "counterexample": {
        "text": "Один из отклонённых платежей, несмотря на статус rejected, изменил остатки; успешный соседний платёж обработан правильно.",
        "log": [
          {
            "event": "APP.PAYMENT_RESULT",
            "detail": {
              "index": 1,
              "id": "p-r5-no-account",
              "status": "rejected",
              "reason": "no_account"
            }
          },
          {
            "event": "APP.BALANCE_CHANGED",
            "detail": {
              "index": 1,
              "id": "p-r5-no-account",
              "from": "A",
              "to": "B",
              "amount": 1.0,
              "from_balance_after": 99.0,
              "to_balance_after": 1.0
            }
          },
          {
            "event": "APP.PAYMENT_RESULT",
            "detail": {
              "index": 2,
              "id": "p-r5-limit",
              "status": "rejected",
              "reason": "limit"
            }
          },
          {
            "event": "APP.PAYMENT_RESULT",
            "detail": {
              "index": 3,
              "id": "p-r5-funds",
              "status": "rejected",
              "reason": "funds"
            }
          },
          {
            "event": "APP.PAYMENT_RESULT",
            "detail": {
              "index": 4,
              "id": "p-r5-done",
              "status": "done",
              "reason": null
            }
          },
          {
            "event": "APP.BALANCE_CHANGED",
            "detail": {
              "index": 4,
              "id": "p-r5-done",
              "from": "A",
              "to": "B",
              "amount": 5.0,
              "from_balance_after": 95.0,
              "to_balance_after": 6.0
            }
          }
        ]
      }
    }
  ]
}
>>>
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

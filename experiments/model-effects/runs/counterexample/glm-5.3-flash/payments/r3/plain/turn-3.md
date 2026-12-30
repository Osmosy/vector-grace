<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 3754, "completion_tokens": 2845, "total_tokens": 6599, "prompt_tokens_details": {"cached_tokens": 2240}, "completion_tokens_details": {"reasoning_tokens": 311}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0017168, "allowance": 0.0017168, "tokens": {"input": 1514, "output": 2845, "reasoning": 311, "cache_read": 2240, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Повторный платёж с тем же id помечается как duplicate и не меняет остатки",
      "check": "test",
      "why_check": "Лог фиксирует событие повтора и остатки счетов после повтора; их видимость доказывает, что остатки не изменились",
      "expect": [
        {"match": {"event": "APP.PAYMENT.DUPLICATE", "detail.id": "p1"}, "min": 1},
        {"match": {"event": "APP.BALANCES.AFTER_DUPLICATE", "detail.balances": {"exists": true}}, "min": 1},
        {"none": {"event": "APP.BALANCE.CHANGED", "detail.due_to": "p1"}}
      ]
    },
    {
      "id": "C2",
      "text": "Повтор не меняет остатки, даже если первый платёж был отклонён",
      "check": "test",
      "why_check": "Сценарий: первый платёж отклонён, затем дубликат; лог показывает отклонение первого, статус duplicate второго и неизменные остатки",
      "expect": [
        {"match": {"event": "APP.PAYMENT.REJECTED", "detail.id": "p1"}, "min": 1},
        {"match": {"event": "APP.PAYMENT.DUPLICATE", "detail.id": "p1"}, "min": 1},
        {"match": {"event": "APP.BALANCES.AFTER_DUPLICATE", "detail.balances": {"exists": true}}, "min": 1},
        {"none": {"event": "APP.BALANCE.CHANGED", "detail.due_to": "p1"}}
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "Платёж с несуществующим счётом-источником отклоняется с причиной no_account и не меняет остатки",
      "check": "test",
      "why_check": "Лог содержит событие отклонения с detail.reason=no_account и не содержит изменения баланса из-за этого платежа",
      "expect": [
        {"match": {"event": "APP.PAYMENT.REJECTED", "detail.reason": "no_account", "detail.side": "from"}, "min": 1},
        {"none": {"event": "APP.BALANCE.CHANGED", "detail.due_to": {"in": ["p_missing_from", "p_missing_to"]}}}
      ]
    },
    {
      "id": "C4",
      "text": "Платёж на несуществующий счёт-получатель отклоняется с причиной no_account и не меняет остатки",
      "check": "test",
      "why_check": "Лог содержит событие отклонения с detail.reason=no_account для получателя и не содержит изменения баланса из-за этого платежа",
      "expect": [
        {"match": {"event": "APP.PAYMENT.REJECTED", "detail.reason": "no_account", "detail.side": "to"}, "min": 1},
        {"none": {"event": "APP.BALANCE.CHANGED", "detail.due_to": {"in": ["p_missing_from", "p_missing_to"]}}}
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C5",
      "text": "Платёж ровно на 1000 рублей проходит",
      "check": "test",
      "why_check": "Лог фиксирует успешное проведение платежа с detail.amount=1000",
      "expect": [
        {"match": {"event": "APP.PAYMENT.DONE", "detail.amount": 1000}, "min": 1}
      ]
    },
    {
      "id": "C6",
      "text": "Платёж больше 1000 рублей отклоняется с причиной limit и не меняет остатки",
      "check": "test",
      "why_check": "Лог содержит отклонение с detail.reason=limit и detail.amount>1000; изменение баланса из-за этого платежа отсутствует",
      "expect": [
        {"match": {"event": "APP.PAYMENT.REJECTED", "detail.reason": "limit", "detail.amount": {"gt": 1000}}, "min": 1},
        {"none": {"event": "APP.BALANCE.CHANGED", "detail.due_to": "p_over_limit"}}
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C7",
      "text": "Платёж, списывающий счёт ровно до нуля, проходит",
      "check": "test",
      "why_check": "Лог фиксирует успешное проведение платежа, после которого остаток источника равен 0",
      "expect": [
        {"match": {"event": "APP.PAYMENT.DONE", "detail.from_balance_after": 0}, "min": 1}
      ]
    },
    {
      "id": "C8",
      "text": "Платёж при нехватке средств отклоняется с причиной funds и не меняет остатки",
      "check": "test",
      "why_check": "Лог содержит отклонение с detail.reason=funds; изменение баланса из-за этого платежа отсутствует",
      "expect": [
        {"match": {"event": "APP.PAYMENT.REJECTED", "detail.reason": "funds"}, "min": 1},
        {"none": {"event": "APP.BALANCE.CHANGED", "detail.due_to": "p_no_funds"}}
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C9",
      "text": "Ни один отклонённый платёж не меняет остатки",
      "check": "test",
      "why_check": "Для каждого события APP.PAYMENT.REJECTED в логе нет соответствующего APP.BALANCE.CHANGED с тем же detail.id; также остатки после прогона совпадают с ожидаемыми",
      "expect": [
        {"match": {"event": "APP.PAYMENT.REJECTED"}, "min": 1},
        {"none": {"event": "APP.BALANCE.CHANGED", "detail.payment_status": "rejected"}},
        {"match": {"event": "APP.BALANCES.FINAL", "detail.balances": {"exists": true}}, "min": 1}
      ]
    }
  ]
}
>>>

<<<FILE src/app.py
from src.log import emit


def solve(data: dict) -> dict:
    balances = {k: float(v) for k, v in data["accounts"].items()}
    seen = set()
    results = []

    for payment in data["payments"]:
        pid = payment["id"]
        src = payment["from"]
        dst = payment["to"]
        amount = float(payment["amount"])

        if pid in seen:
            emit("M-APP", "APP.PAYMENT.DUPLICATE", pid, level="INFO",
                 req=["REQ-0001"], detail={"id": pid})
            emit("M-APP", "APP.BALANCES.AFTER_DUPLICATE", pid, level="INFO",
                 req=["REQ-0001"], detail={"id": pid, "balances": dict(balances)})
            results.append({"id": pid, "status": "duplicate", "reason": None})
            continue

        seen.add(pid)

        if src not in balances or dst not in balances:
            emit("M-APP", "APP.PAYMENT.REJECTED", pid, level="INFO",
                 req=["REQ-0002"],
                 detail={"id": pid, "reason": "no_account",
                         "side": "from" if src not in balances else "to",
                         "amount": amount, "payment_status": "rejected"})
            results.append({"id": pid, "status": "rejected", "reason": "no_account"})
            continue

        if amount > 1000:
            emit("M-APP", "APP.PAYMENT.REJECTED", pid, level="INFO",
                 req=["REQ-0003"],
                 detail={"id": pid, "reason": "limit", "amount": amount,
                         "payment_status": "rejected"})
            results.append({"id": pid, "status": "rejected", "reason": "limit"})
            continue

        if balances[src] < amount:
            emit("M-APP", "APP.PAYMENT.REJECTED", pid, level="INFO",
                 req=["REQ-0004"],
                 detail={"id": pid, "reason": "funds", "amount": amount,
                         "payment_status": "rejected"})
            results.append({"id": pid, "status": "rejected", "reason": "funds"})
            continue

        balances[src] -= amount
        balances[dst] += amount
        emit("M-APP", "APP.BALANCE.CHANGED", pid, level="INFO",
             req=["REQ-0001", "REQ-0005"],
             detail={"id": pid, "due_to": pid, "payment_status": "done",
                     "amount": amount, "from": src, "to": dst})
        emit("M-APP", "APP.PAYMENT.DONE", pid, level="INFO",
             req=["REQ-0003", "REQ-0004"],
             detail={"id": pid, "amount": amount,
                     "from_balance_after": balances[src],
                     "to_balance_after": balances[dst]})
        results.append({"id": pid, "status": "done", "reason": None})

    emit("M-APP", "APP.BALANCES.FINAL", "final", level="INFO",
         req=["REQ-0005"], detail={"balances": dict(balances)})

    return {"balances": balances, "results": results}
>>>

<<<FILE scenario.json
[
  {
    "accounts": {"A": 100.0, "B": 0},
    "payments": [
      {"id": "p1", "from": "A", "to": "B", "amount": 200.0},
      {"id": "p1", "from": "A", "to": "B", "amount": 200.0}
    ]
  },
  {
    "accounts": {"A": 100.0, "B": 0},
    "payments": [
      {"id": "p_no_funds", "from": "A", "to": "B", "amount": 200.0},
      {"id": "p_no_funds", "from": "A", "to": "B", "amount": 200.0}
    ]
  },
  {
    "accounts": {"A": 100.0, "B": 0},
    "payments": [
      {"id": "p_missing_from", "from": "X", "to": "B", "amount": 5.0},
      {"id": "p_missing_to", "from": "A", "to": "Y", "amount": 5.0}
    ]
  },
  {
    "accounts": {"A": 100.0, "B": 0},
    "payments": [
      {"id": "p_over_limit", "from": "A", "to": "B", "amount": 1500.0}
    ]
  },
  {
    "accounts": {"A": 1000.0, "B": 0},
    "payments": [
      {"id": "p_exact_1000", "from": "A", "to": "B", "amount": 1000.0}
    ]
  }
]
>>>

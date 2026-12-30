<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 4789, "completion_tokens": 4528, "total_tokens": 9317, "prompt_tokens_details": {"cached_tokens": 3360}, "completion_tokens_details": {"reasoning_tokens": 928}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00257915, "allowance": 0.00257915, "tokens": {"input": 1429, "output": 4528, "reasoning": 928, "cache_read": 3360, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Повторный платёж с уже встречавшимся id помечается как duplicate и не меняет остатки",
      "check": "test",
      "why_check": "Повтор платежа p2 виден в логе как APP.PAYMENT.DUPLICATE, а списаний/зачислений с payment_id=p2 нет — значит остатки не изменились",
      "expect": [
        {"match": {"event": "APP.PAYMENT.DUPLICATE", "detail.payment_id": "p2"}, "min": 1},
        {"none": {"event": "APP.BALANCE.CHANGE", "detail.payment_id": "p2"}},
        {"none": {"event": "APP.PAYMENT.REJECTED", "detail.payment_id": "p2"}},
        {"none": {"event": "APP.PAYMENT.ACCEPTED", "detail.payment_id": "p2"}}
      ],
      "counterexample": {
        "text": "Повторный платёж p2 применён второй раз: появились изменения остатков",
        "log": [
          {"event": "APP.PAYMENT.DUPLICATE", "detail": {"payment_id": "p2"}},
          {"event": "APP.BALANCE.CHANGE", "detail": {"payment_id": "p2", "account": "A", "delta": -10.5}},
          {"event": "APP.BALANCE.CHANGE", "detail": {"payment_id": "p2", "account": "B", "delta": 10.5}}
        ]
      }
    },
    {
      "id": "C2",
      "text": "Duplicate-статус ставится даже если первая попытка была отклонена",
      "check": "test",
      "why_check": "Первый платёж p3 отклонён (REJECTED), повтор p3 всё равно DUPLICATE, а не REJECTED и не ACCEPTED",
      "expect": [
        {"match": {"event": "APP.PAYMENT.REJECTED", "detail.payment_id": "p3"}, "min": 1},
        {"match": {"event": "APP.PAYMENT.DUPLICATE", "detail.payment_id": "p3"}, "min": 1},
        {"none": {"event": "APP.PAYMENT.ACCEPTED", "detail.payment_id": "p3"}},
        {"none": {"event": "APP.BALANCE.CHANGE", "detail.payment_id": "p3"}}
      ],
      "counterexample": {
        "text": "Повтор отклонённого платежа снова отклонён вместо duplicate",
        "log": [
          {"event": "APP.PAYMENT.REJECTED", "detail": {"payment_id": "p3", "reason": "funds"}},
          {"event": "APP.PAYMENT.REJECTED", "detail": {"payment_id": "p3", "reason": "funds"}}
        ]
      }
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "Платёж с несуществующим счётом отклоняется с причиной no_account",
      "check": "test",
      "why_check": "В логе есть APP.PAYMENT.REJECTED с reason=no_account для платежа p4, и этот платёж не был принят",
      "expect": [
        {"match": {"event": "APP.PAYMENT.REJECTED", "detail.payment_id": "p4", "detail.reason": "no_account"}, "min": 1},
        {"none": {"event": "APP.PAYMENT.ACCEPTED", "detail.payment_id": "p4"}},
        {"none": {"event": "APP.BALANCE.CHANGE", "detail.payment_id": "p4"}}
      ],
      "counterexample": {
        "text": "Платёж с неизвестным счётом принят вместо отклонения",
        "log": [
          {"event": "APP.PAYMENT.ACCEPTED", "detail": {"payment_id": "p4", "amount": 10.5}},
          {"event": "APP.BALANCE.CHANGE", "detail": {"payment_id": "p4", "account": "X", "delta": -10.5}}
        ]
      }
    },
    {
      "id": "C4",
      "text": "Платёж на несуществующий счёт тоже отклоняется с no_account",
      "check": "test",
      "why_check": "Платёж p5 (получатель Y отсутствует) отклонён с reason=no_account, при этом не принят и не менял остатки",
      "expect": [
        {"match": {"event": "APP.PAYMENT.REJECTED", "detail.payment_id": "p5", "detail.reason": "no_account"}, "min": 1},
        {"none": {"event": "APP.BALANCE.CHANGE", "detail.payment_id": "p5"}},
        {"none": {"event": "APP.PAYMENT.ACCEPTED", "detail.payment_id": "p5"}}
      ],
      "counterexample": {
        "text": "Платёж на неизвестный счёт отклонён с другой причиной (funds), хотя счёта нет",
        "log": [
          {"event": "APP.PAYMENT.REJECTED", "detail": {"payment_id": "p5", "reason": "funds"}},
          {"event": "APP.PAYMENT.ACCEPTED", "detail": {"payment_id": "p5", "amount": 5.0}}
        ]
      }
    }
  ],
  "REQ-0003": [
    {
      "id": "C5",
      "text": "Платёж больше 1000 рублей отклоняется с причиной limit",
      "check": "test",
      "why_check": "Платёж p6 на 1500 рублей отклонён с reason=limit и не принят",
      "expect": [
        {"match": {"event": "APP.PAYMENT.REJECTED", "detail.payment_id": "p6", "detail.reason": "limit", "detail.amount": {"gt": 1000}}, "min": 1},
        {"none": {"event": "APP.PAYMENT.ACCEPTED", "detail.payment_id": "p6"}},
        {"none": {"event": "APP.BALANCE.CHANGE", "detail.payment_id": "p6"}}
      ],
      "counterexample": {
        "text": "Платёж 1500 рублей принят — лимит не проверяется",
        "log": [
          {"event": "APP.PAYMENT.ACCEPTED", "detail": {"payment_id": "p6", "amount": 1500}},
          {"event": "APP.BALANCE.CHANGE", "detail": {"payment_id": "p6", "account": "A", "delta": -1500}}
        ]
      }
    },
    {
      "id": "C6",
      "text": "Платёж ровно на 1000 рублей разрешён",
      "check": "test",
      "why_check": "Платёж p7 на 1000 рублей принят (APP.PAYMENT.ACCEPTED), отклонения с reason=limit для него нет",
      "expect": [
        {"match": {"event": "APP.PAYMENT.ACCEPTED", "detail.payment_id": "p7", "detail.amount": 1000}, "min": 1},
        {"none": {"event": "APP.PAYMENT.REJECTED", "detail.payment_id": "p7", "detail.reason": "limit"}}
      ],
      "counterexample": {
        "text": "Граница включена неверно: платёж ровно 1000 рублей отклонён по limit",
        "log": [
          {"event": "APP.PAYMENT.REJECTED", "detail": {"payment_id": "p7", "reason": "limit", "amount": 1000}}
        ]
      }
    }
  ],
  "REQ-0004": [
    {
      "id": "C7",
      "text": "Платёж при нехватке средств отклоняется с причиной funds",
      "check": "test",
      "why_check": "Платёж p8 на сумму больше остатка счёта B отклонён с reason=funds и не принят",
      "expect": [
        {"match": {"event": "APP.PAYMENT.REJECTED", "detail.payment_id": "p8", "detail.reason": "funds"}, "min": 1},
        {"none": {"event": "APP.PAYMENT.ACCEPTED", "detail.payment_id": "p8"}},
        {"none": {"event": "APP.BALANCE.CHANGE", "detail.payment_id": "p8"}}
      ],
      "counterexample": {
        "text": "Платёж больше остатка принят, остаток стал отрицательным",
        "log": [
          {"event": "APP.PAYMENT.ACCEPTED", "detail": {"payment_id": "p8", "amount": 500}},
          {"event": "APP.BALANCE.CHANGE", "detail": {"payment_id": "p8", "account": "B", "delta": -500}},
          {"event": "APP.BALANCE.SNAPSHOT", "detail": {"account": "B", "balance": -450.5}}
        ]
      }
    },
    {
      "id": "C8",
      "text": "Списание всего остатка до нуля разрешено",
      "check": "test",
      "why_check": "Платёж p9 на весь остаток счёта A принят, а снапшот показывает баланс A ровно 0",
      "expect": [
        {"match": {"event": "APP.PAYMENT.ACCEPTED", "detail.payment_id": "p9"}, "min": 1},
        {"match": {"event": "APP.BALANCE.SNAPSHOT", "detail.account": "A", "detail.balance": 0}, "min": 1},
        {"none": {"event": "APP.PAYMENT.REJECTED", "detail.payment_id": "p9", "detail.reason": "funds"}}
      ],
      "counterexample": {
        "text": "Списание до нуля запрещено: платёж на весь остаток отклонён по funds",
        "log": [
          {"event": "APP.PAYMENT.REJECTED", "detail": {"payment_id": "p9", "reason": "funds", "amount": 79.0}}
        ]
      }
    }
  ],
  "REQ-0005": [
    {
      "id": "C9",
      "text": "Ни один отклонённый платёж не меняет остатки",
      "check": "test",
      "why_check": "Для каждого отклонённого платежа (p3, p4, p5, p6, p8) в логе нет ни одного APP.BALANCE.CHANGE с его payment_id",
      "expect": [
        {"match": {"event": "APP.PAYMENT.REJECTED", "detail.reason": {"in": ["no_account", "limit", "funds"]}}, "min": 1},
        {"none": {"event": "APP.BALANCE.CHANGE", "detail.payment_id": {"in": ["p3", "p4", "p5", "p6", "p8"]}}}
      ],
      "counterexample": {
        "text": "Отклонённый по funds платёж p8 всё же списал деньги со счёта",
        "log": [
          {"event": "APP.PAYMENT.REJECTED", "detail": {"payment_id": "p8", "reason": "funds"}},
          {"event": "APP.BALANCE.CHANGE", "detail": {"payment_id": "p8", "account": "B", "delta": -500}},
          {"event": "APP.BALANCE.SNAPSHOT", "detail": {"account": "B", "balance": -450.5}}
        ]
      }
    }
  ]
}
>>>

<<<FILE src/app.py
from src.log import emit


def solve(data: dict) -> dict:
    accounts = {k: float(v) for k, v in data.get("accounts", {}).items()}
    seen = set()
    results = []

    for payment in data.get("payments", []):
        pid = payment.get("id")
        src = payment.get("from")
        dst = payment.get("to")
        amount = float(payment.get("amount", 0))

        if pid in seen:
            emit("M-APP", "APP.PAYMENT.DUPLICATE", "c-1", level="INFO",
                 req=["REQ-0001"], detail={"payment_id": pid})
            results.append({"id": pid, "status": "duplicate", "reason": None})
            continue

        seen.add(pid)

        reason = None
        if src not in accounts or dst not in accounts:
            reason = "no_account"
        elif amount > 1000:
            reason = "limit"
        elif accounts[src] < amount:
            reason = "funds"

        if reason is not None:
            emit("M-APP", "APP.PAYMENT.REJECTED", "c-1", level="INFO",
                 req=["REQ-0002", "REQ-0003", "REQ-0004", "REQ-0005"],
                 detail={"payment_id": pid, "reason": reason, "amount": amount})
            results.append({"id": pid, "status": "rejected", "reason": reason})
            continue

        accounts[src] -= amount
        accounts[dst] += amount

        emit("M-APP", "APP.PAYMENT.ACCEPTED", "c-1", level="INFO",
             req=["REQ-0003", "REQ-0004"],
             detail={"payment_id": pid, "amount": amount})
        emit("M-APP", "APP.BALANCE.CHANGE", "c-1", level="INFO",
             req=["REQ-0001", "REQ-0005"],
             detail={"payment_id": pid, "account": src, "delta": -amount})
        emit("M-APP", "APP.BALANCE.CHANGE", "c-1", level="INFO",
             req=["REQ-0001", "REQ-0005"],
             detail={"payment_id": pid, "account": dst, "delta": amount})
        emit("M-APP", "APP.BALANCE.SNAPSHOT", "c-1", level="INFO",
             req=["REQ-0004"],
             detail={"account": src, "balance": accounts[src]})
        emit("M-APP", "APP.BALANCE.SNAPSHOT", "c-1", level="INFO",
             req=["REQ-0004"],
             detail={"account": dst, "balance": accounts[dst]})

        results.append({"id": pid, "status": "done", "reason": None})

    return {"balances": accounts, "results": results}
>>>

<<<FILE scenario.json
[
  {
    "accounts": {"A": 100.0, "B": 0, "C": 2000.0, "D": 0},
    "payments": [
      {"id": "p1", "from": "A", "to": "B", "amount": 10.5},
      {"id": "p2", "from": "A", "to": "B", "amount": 10.5},
      {"id": "p2", "from": "A", "to": "B", "amount": 10.5},
      {"id": "p3", "from": "B", "to": "A", "amount": 500.0},
      {"id": "p3", "from": "B", "to": "A", "amount": 500.0},
      {"id": "p4", "from": "X", "to": "A", "amount": 5.0},
      {"id": "p5", "from": "B", "to": "Y", "amount": 5.0},
      {"id": "p6", "from": "A", "to": "B", "amount": 1500.0},
      {"id": "p7", "from": "C", "to": "D", "amount": 1000.0},
      {"id": "p8", "from": "B", "to": "A", "amount": 500.0},
      {"id": "p9", "from": "A", "to": "B", "amount": 79.0}
    ]
  }
]
>>>

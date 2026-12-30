<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 4555, "completion_tokens": 3465, "total_tokens": 8020, "prompt_tokens_details": {"cached_tokens": 3360}, "completion_tokens_details": {"reasoning_tokens": 56}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00201255, "allowance": 0.00201255, "tokens": {"input": 1195, "output": 3465, "reasoning": 56, "cache_read": 3360, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Повторный платёж с тем же id помечается как duplicate и не меняет остатки, даже если первый платёж был отклонён",
      "check": "test",
      "why_check": "лог содержит событие APP.PAYMENT.DUPLICATE для повторного id, а события APP.BALANCE.CHANGE несут payment_id — по нему видно, что списаний/зачислений для дубликата нет",
      "expect": [
        {"match": {"event": "APP.PAYMENT.DUPLICATE", "detail.id": "p1"}, "min": 1},
        {"none": {"event": "APP.BALANCE.CHANGE", "detail.payment_id": "p1", "detail.attempt": 2}}
      ],
      "counterexample": {
        "text": "дубликат отклонённого платежа снова списал деньги",
        "log": [
          {"event": "APP.PAYMENT.REJECTED", "detail": {"id": "p1", "attempt": 1, "reason": "funds"}},
          {"event": "APP.PAYMENT.DUPLICATE", "detail": {"id": "p1", "attempt": 2}},
          {"event": "APP.BALANCE.CHANGE", "detail": {"payment_id": "p1", "attempt": 2, "account": "A", "delta": -10.5}},
          {"event": "APP.BALANCE.CHANGE", "detail": {"payment_id": "p1", "attempt": 2, "account": "B", "delta": 10.5}}
        ]
      }
    }
  ],
  "REQ-0002": [
    {
      "id": "C2",
      "text": "Платёж с несуществующим счётом-отправителем или получателем отклоняется с причиной no_account и не применяется",
      "check": "test",
      "why_check": "в логе есть APP.PAYMENT.REJECTED с detail.reason = no_account для платежа с неизвестным счётом, и нет APP.PAYMENT.ACCEPTED для этого id",
      "expect": [
        {"match": {"event": "APP.PAYMENT.REJECTED", "detail.id": "pX", "detail.reason": "no_account"}, "min": 1},
        {"none": {"event": "APP.PAYMENT.ACCEPTED", "detail.id": "pX"}}
      ],
      "counterexample": {
        "text": "платёж на несуществующий счёт прошёл как обычный",
        "log": [
          {"event": "APP.PAYMENT.REJECTED", "detail": {"id": "pOTHER", "reason": "funds"}},
          {"event": "APP.PAYMENT.ACCEPTED", "detail": {"id": "pX", "from": "A", "to": "GHOST", "amount": 10.0}},
          {"event": "APP.BALANCE.CHANGE", "detail": {"payment_id": "pX", "account": "A", "delta": -10.0}},
          {"event": "APP.BALANCE.CHANGE", "detail": {"payment_id": "pX", "account": "GHOST", "delta": 10.0}}
        ]
      }
    },
    {
      "id": "C3",
      "text": "Платёж с неизвестным счётом не был применён (нет ACCEPTED для него)",
      "check": "test",
      "why_check": "отсутствие APP.PAYMENT.ACCEPTED для этого id показывает, что платёж не прошёл",
      "expect": [
        {"none": {"event": "APP.PAYMENT.ACCEPTED", "detail.id": "pX"}}
      ],
      "counterexample": {
        "text": "платёж с неизвестным счётом получил статус done",
        "log": [
          {"event": "APP.PAYMENT.REJECTED", "detail": {"id": "pOTHER", "reason": "funds"}},
          {"event": "APP.PAYMENT.ACCEPTED", "detail": {"id": "pX", "from": "A", "to": "GHOST", "amount": 10.0}}
        ]
      }
    }
  ],
  "REQ-0003": [
    {
      "id": "C4",
      "text": "Платёж больше 1000 рублей отклоняется с причиной limit и не применяется",
      "check": "test",
      "why_check": "в логе есть APP.PAYMENT.REJECTED с detail.reason = limit для платежа на 1500 рублей, и нет APP.PAYMENT.ACCEPTED для этого id",
      "expect": [
        {"match": {"event": "APP.PAYMENT.REJECTED", "detail.id": "pBIG", "detail.reason": "limit", "detail.amount": 1500.0}, "min": 1},
        {"none": {"event": "APP.PAYMENT.ACCEPTED", "detail.id": "pBIG"}}
      ],
      "counterexample": {
        "text": "платёж на 1500 рублей прошёл как обычный",
        "log": [
          {"event": "APP.PAYMENT.REJECTED", "detail": {"id": "pOTHER", "reason": "funds"}},
          {"event": "APP.PAYMENT.ACCEPTED", "detail": {"id": "pBIG", "amount": 1500.0}},
          {"event": "APP.BALANCE.CHANGE", "detail": {"payment_id": "pBIG", "account": "A", "delta": -1500.0}}
        ]
      }
    },
    {
      "id": "C5",
      "text": "Ни один применённый платёж не превышает 1000 рублей, при этом ровно 1000 разрешено",
      "check": "test",
      "why_check": "среди событий APP.PAYMENT.ACCEPTED нет сумм больше 1000, а платёж ровно на 1000 присутствует со статусом done",
      "expect": [
        {"none": {"event": "APP.PAYMENT.ACCEPTED", "detail.amount": {"gt": 1000}}},
        {"match": {"event": "APP.PAYMENT.ACCEPTED", "detail.amount": 1000}, "min": 1}
      ],
      "counterexample": {
        "text": "проверка пропускает платежи на 1000.01, считая их допустимыми",
        "log": [
          {"event": "APP.PAYMENT.ACCEPTED", "detail": {"id": "pMAX", "amount": 1000}},
          {"event": "APP.PAYMENT.ACCEPTED", "detail": {"id": "pOVER", "amount": 1000.01}}
        ]
      }
    }
  ],
  "REQ-0004": [
    {
      "id": "C6",
      "text": "Платёж при нехватке средств отклоняется с причиной funds и не применяется",
      "check": "test",
      "why_check": "в логе есть APP.PAYMENT.REJECTED с detail.reason = funds для платежа, превышающего баланс, и нет APP.PAYMENT.ACCEPTED для этого id",
      "expect": [
        {"match": {"event": "APP.PAYMENT.REJECTED", "detail.id": "pPOOR", "detail.reason": "funds"}, "min": 1},
        {"none": {"event": "APP.PAYMENT.ACCEPTED", "detail.id": "pPOOR"}}
      ],
      "counterexample": {
        "text": "платёж больше баланса прошёл и увёл счёт в минус",
        "log": [
          {"event": "APP.PAYMENT.REJECTED", "detail": {"id": "pOTHER", "reason": "limit"}},
          {"event": "APP.PAYMENT.ACCEPTED", "detail": {"id": "pPOOR", "amount": 500.0}},
          {"event": "APP.BALANCE.CHANGE", "detail": {"payment_id": "pPOOR", "account": "B", "delta": -500.0, "balance_after": -400.0}}
        ]
      }
    },
    {
      "id": "C7",
      "text": "Списание всего до нуля разрешено: платёж ровно по остатку применяется",
      "check": "test",
      "why_check": "платёж, равный остатку счёта, получает APP.PAYMENT.ACCEPTED, а соответствующий APP.BALANCE.CHANGE выводит баланс ровно в 0; отклонения этого платежа нет",
      "expect": [
        {"match": {"event": "APP.PAYMENT.ACCEPTED", "detail.id": "pEXACT"}, "min": 1},
        {"match": {"event": "APP.BALANCE.CHANGE", "detail.payment_id": "pEXACT", "detail.balance_after": 0}, "min": 1},
        {"none": {"event": "APP.PAYMENT.REJECTED", "detail.id": "pEXACT"}}
      ],
      "counterexample": {
        "text": "списание до нуля запрещено — корректный платёж по остатку отклонён",
        "log": [
          {"event": "APP.PAYMENT.REJECTED", "detail": {"id": "pEXACT", "reason": "funds"}},
          {"event": "APP.BALANCE.CHANGE", "detail": {"payment_id": "pOTHER", "account": "A", "delta": -10.0, "balance_after": 90.0}}
        ]
      }
    }
  ],
  "REQ-0005": [
    {
      "id": "C8",
      "text": "Отклонённый платёж не меняет остатки: нет APP.BALANCE.CHANGE с его payment_id",
      "check": "test",
      "why_check": "каждое изменение баланса привязано к payment_id; для отклонённого id таких событий нет",
      "expect": [
        {"match": {"event": "APP.PAYMENT.REJECTED", "detail.id": "pBAD", "detail.reason": "funds"}, "min": 1},
        {"none": {"event": "APP.BALANCE.CHANGE", "detail.payment_id": "pBAD"}}
      ],
      "counterexample": {
        "text": "отклонённый платёж всё же списал деньги",
        "log": [
          {"event": "APP.PAYMENT.REJECTED", "detail": {"id": "pBAD", "reason": "funds"}},
          {"event": "APP.PAYMENT.ACCEPTED", "detail": {"id": "pGOOD", "amount": 5.0}},
          {"event": "APP.BALANCE.CHANGE", "detail": {"payment_id": "pGOOD", "account": "A", "delta": -5.0}},
          {"event": "APP.BALANCE.CHANGE", "detail": {"payment_id": "pBAD", "account": "A", "delta": -999.0}}
        ]
      }
    }
  ]
}
>>>

<<<FILE src/app.py
from src.log import emit


def solve(data: dict) -> dict:
    accounts = dict(data.get("accounts", {}))
    payments = data.get("payments", [])
    seen = set()
    attempt = {}
    results = []

    for p in payments:
        pid = p["id"]
        attempt[pid] = attempt.get(pid, 0) + 1
        att = attempt[pid]

        if pid in seen:
            emit("M-APP", "APP.PAYMENT.DUPLICATE", "c-1", level="INFO",
                 req=["REQ-0001"], detail={"id": pid, "attempt": att})
            results.append({"id": pid, "status": "duplicate", "reason": None})
            continue

        seen.add(pid)
        frm = p.get("from")
        to = p.get("to")
        amount = p.get("amount")

        reason = None
        if frm not in accounts or to not in accounts:
            reason = "no_account"
        elif amount > 1000:
            reason = "limit"
        elif accounts[frm] < amount:
            reason = "funds"

        if reason is not None:
            emit("M-APP", "APP.PAYMENT.REJECTED", "c-1", level="INFO",
                 req=["REQ-0002", "REQ-0003", "REQ-0004", "REQ-0005"],
                 detail={"id": pid, "attempt": att, "reason": reason,
                         "amount": amount, "from": frm, "to": to})
            results.append({"id": pid, "status": "rejected", "reason": reason})
            continue

        emit("M-APP", "APP.PAYMENT.ACCEPTED", "c-1", level="INFO",
             req=["REQ-0003", "REQ-0004"],
             detail={"id": pid, "attempt": att, "amount": amount,
                     "from": frm, "to": to})

        accounts[frm] = round(accounts[frm] - amount, 10)
        accounts[to] = round(accounts[to] + amount, 10)

        emit("M-APP", "APP.BALANCE.CHANGE", "c-1", level="INFO",
             req=["REQ-0001", "REQ-0004", "REQ-0005"],
             detail={"payment_id": pid, "attempt": att, "account": frm,
                     "delta": -amount, "balance_after": accounts[frm]})
        emit("M-APP", "APP.BALANCE.CHANGE", "c-1", level="INFO",
             req=["REQ-0001", "REQ-0004", "REQ-0005"],
             detail={"payment_id": pid, "attempt": att, "account": to,
                     "delta": amount, "balance_after": accounts[to]})

        results.append({"id": pid, "status": "done", "reason": None})

    return {"balances": accounts, "results": results}
>>>

<<<FILE scenario.json
[
  {
    "accounts": {"A": 100.0, "B": 0.0, "C": 50.0, "D": 2000.0},
    "payments": [
      {"id": "p1", "from": "A", "to": "B", "amount": 10.5},
      {"id": "p1", "from": "A", "to": "B", "amount": 10.5},
      {"id": "pX", "from": "A", "to": "GHOST", "amount": 10.0},
      {"id": "pBIG", "from": "A", "to": "B", "amount": 1500.0},
      {"id": "pMAX", "from": "D", "to": "A", "amount": 1000.0},
      {"id": "pPOOR", "from": "B", "to": "A", "amount": 500.0},
      {"id": "pBAD", "from": "B", "to": "A", "amount": 20.0},
      {"id": "pGOOD", "from": "B", "to": "A", "amount": 5.0},
      {"id": "pEXACT", "from": "C", "to": "B", "amount": 50.0}
    ]
  }
]
>>>

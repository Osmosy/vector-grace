<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 4740, "completion_tokens": 4580, "total_tokens": 9320, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 1083}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.003001, "allowance": 0.003001, "tokens": {"input": 4740, "output": 4580, "reasoning": 1083, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Повторный id помечается статусом duplicate и не проходит обработку заново",
      "check": "test",
      "why_check": "каждый платёж получает ровно одну запись-решение; у повторного id решение — PAY.DUPLICATE, а не DONE/REJECTED",
      "expect": [
        {"match": {"event": "PAY.DUPLICATE", "detail.id": "p1"}, "min": 1},
        {"none": {"event": "PAY.DONE", "detail.id": "p1", "detail.attempt": {"gt": 1}}},
        {"none": {"event": "PAY.REJECTED", "detail.id": "p1", "detail.attempt": {"gt": 1}}}
      ],
      "counterexample": {
        "text": "повторный платёж обработан как обычный и изменил остатки",
        "log": [
          {"event": "PAY.REJECTED", "detail": {"id": "p1", "attempt": 1, "reason": "funds", "amount": 10.5}},
          {"event": "PAY.DONE", "detail": {"id": "p1", "attempt": 2, "from": "A", "to": "B", "amount": 10.5, "balance_from_after": 89.5}}
        ]
      }
    },
    {
      "id": "C2",
      "text": "Даже если первый платёж с этим id был отклонён, повтор всё равно duplicate, а не повторная попытка",
      "check": "test",
      "why_check": "первый платёж отклонён (видна PAY.REJECTED), повтор получает PAY.DUPLICATE; второй записи-решения с тем же id нет",
      "expect": [
        {"match": {"event": "PAY.REJECTED", "detail.id": "F0", "detail.attempt": 1}, "min": 1},
        {"match": {"event": "PAY.DUPLICATE", "detail.id": "F0"}, "min": 1},
        {"none": {"event": "PAY.REJECTED", "detail.id": "F0", "detail.attempt": 2}}
      ],
      "counterexample": {
        "text": "после отклонённого платежа повтор снова отклонён вместо duplicate",
        "log": [
          {"event": "PAY.REJECTED", "detail": {"id": "F0", "attempt": 1, "reason": "no_account"}},
          {"event": "PAY.REJECTED", "detail": {"id": "F0", "attempt": 2, "reason": "no_account"}}
        ]
      }
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "Платёж с несуществующим счётом отклоняется с причиной no_account и не исполняется",
      "check": "test",
      "why_check": "видна запись PAY.REJECTED с reason no_account для этого платежа и нет его исполнения PAY.DONE",
      "expect": [
        {"match": {"event": "PAY.REJECTED", "detail.id": "nx1", "detail.reason": "no_account"}, "min": 1},
        {"none": {"event": "PAY.DONE", "detail.id": "nx1"}}
      ],
      "counterexample": {
        "text": "платёж с неизвестным счётом исполнен",
        "log": [
          {"event": "PAY.REJECTED", "detail": {"id": "nx0", "reason": "funds"}},
          {"event": "PAY.DONE", "detail": {"id": "nx1", "from": "X", "to": "B", "amount": 5, "balance_from_after": 95}}
        ]
      }
    },
    {
      "id": "C4",
      "text": "Платёж на несуществующий счёт-получатель тоже отклоняется с no_account",
      "check": "test",
      "why_check": "видна PAY.REJECTED с reason no_account, где неизвестен именно получатель, и нет PAY.DONE",
      "expect": [
        {"match": {"event": "PAY.REJECTED", "detail.id": "nx2", "detail.reason": "no_account", "detail.to": "Z"}, "min": 1},
        {"none": {"event": "PAY.DONE", "detail.id": "nx2"}}
      ],
      "counterexample": {
        "text": "перевод на неизвестный счёт зачислен получателю",
        "log": [
          {"event": "PAY.DONE", "detail": {"id": "nx2", "from": "A", "to": "Z", "amount": 5, "balance_from_after": 95}}
        ]
      }
    }
  ],
  "REQ-0003": [
    {
      "id": "C5",
      "text": "Платёж больше 1000 отклоняется с причиной limit",
      "check": "test",
      "why_check": "видна PAY.REJECTED с reason limit и amount gt 1000, исполнения такого платежа нет",
      "expect": [
        {"match": {"event": "PAY.REJECTED", "detail.reason": "limit", "detail.amount": {"gt": 1000}}, "min": 1},
        {"none": {"event": "PAY.DONE", "detail.amount": {"gt": 1000}}}
      ],
      "counterexample": {
        "text": "платёж на 1500 рублей исполнен",
        "log": [
          {"event": "PAY.DONE", "detail": {"id": "p3", "from": "A", "to": "B", "amount": 1500, "balance_from_after": -1400}}
        ]
      }
    },
    {
      "id": "C6",
      "text": "Ровно 1000 рублей разрешены и исполняются",
      "check": "test",
      "why_check": "видна PAY.DONE с amount ровно 1000 и нет отклонения limit для неё",
      "expect": [
        {"match": {"event": "PAY.DONE", "detail.amount": 1000}, "min": 1},
        {"none": {"event": "PAY.REJECTED", "detail.id": "lim1", "detail.reason": "limit"}},
        {"none": {"event": "PAY.REJECTED", "detail.amount": 1000, "detail.reason": "limit"}}
      ],
      "counterexample": {
        "text": "граница реализована как строго меньше 1000, платёж на 1000 отклонён",
        "log": [
          {"event": "PAY.REJECTED", "detail": {"id": "lim1", "reason": "limit", "amount": 1000}}
        ]
      }
    }
  ],
  "REQ-0004": [
    {
      "id": "C7",
      "text": "Платёж при нехватке денег отклоняется с причиной funds",
      "check": "test",
      "why_check": "видна PAY.REJECTED с reason funds, где amount больше остатка списывающего счёта",
      "expect": [
        {"match": {"event": "PAY.REJECTED", "detail.reason": "funds"}, "min": 1},
        {"none": {"event": "PAY.DONE", "detail.balance_from_after": {"lt": 0}}}
      ],
      "counterexample": {
        "text": "со счёта списали больше, чем было, остаток стал отрицательным",
        "log": [
          {"event": "PAY.DONE", "detail": {"id": "F0", "from": "B", "to": "A", "amount": 10, "balance_from_after": -10}}
        ]
      }
    },
    {
      "id": "C8",
      "text": "Списать весь остаток до нуля можно",
      "check": "test",
      "why_check": "видна PAY.DONE, после которой balance_from_after равен 0, и нет отклонения funds для этого платежа",
      "expect": [
        {"match": {"event": "PAY.DONE", "detail.balance_from_after": 0}, "min": 1},
        {"none": {"event": "PAY.REJECTED", "detail.id": "F1", "detail.reason": "funds"}},
        {"none": {"event": "PAY.REJECTED", "detail.reason": "funds", "detail.balance_from_before": 5}}
      ],
      "counterexample": {
        "text": "списание до нуля запрещено, платёж отклонён при точном остатке",
        "log": [
          {"event": "PAY.REJECTED", "detail": {"id": "F1", "reason": "funds", "amount": 5, "balance_from_before": 5}}
        ]
      }
    }
  ],
  "REQ-0005": [
    {
      "id": "C9",
      "text": "Отклонённый платёж не меняет остатки",
      "check": "test",
      "why_check": "в записи PAY.REJECTED поле balance_from_after отсутствует — отклонение не пишет нового остатка; если бы остаток менялся, оно появилось бы",
      "expect": [
        {"match": {"event": "PAY.REJECTED", "detail.reason": "funds"}, "min": 1},
        {"none": {"event": "PAY.REJECTED", "detail.balance_from_after": {"exists": true}}}
      ],
      "counterexample": {
        "text": "при отклонении остаток всё же изменился",
        "log": [
          {"event": "PAY.REJECTED", "detail": {"id": "F0", "reason": "funds", "balance_from_after": 89.5}}
        ]
      }
    },
    {
      "id": "C10",
      "text": "После отклонённого платежа остатки счетов равны исходным",
      "check": "test",
      "why_check": "после серии с отклонением виден снимок BALANCE.SNAPSHOT с исходными суммами; снимков с изменёнными исходными значениями нет",
      "expect": [
        {"match": {"event": "BALANCE.SNAPSHOT", "detail.F1": 5, "detail.F2": 0}, "min": 1},
        {"none": {"event": "BALANCE.SNAPSHOT", "detail.F1": {"ne": 5}}},
        {"none": {"event": "BALANCE.SNAPSHOT", "detail.F2": {"ne": 0}}}
      ],
      "counterexample": {
        "text": "отклонённый платёж частично списал деньги",
        "log": [
          {"event": "PAY.REJECTED", "detail": {"id": "F1", "reason": "funds"}},
          {"event": "BALANCE.SNAPSHOT", "detail": {"F1": 4.5, "F2": 0}}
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

    emit("M-APP", "BALANCE.SNAPSHOT", "c-1", level="INFO",
         req=["REQ-0005"], detail=dict(accounts))

    results = []
    seen = set()
    for payment in payments:
        pid = payment.get("id")
        src = payment.get("from")
        dst = payment.get("to")
        amount = payment.get("amount")

        if pid in seen:
            emit("M-APP", "PAY.DUPLICATE", "c-1", level="INFO",
                 req=["REQ-0001"], detail={"id": pid})
            results.append({"id": pid, "status": "duplicate", "reason": None})
            continue
        seen.add(pid)

        if src not in accounts or dst not in accounts:
            emit("M-APP", "PAY.REJECTED", "c-1", level="INFO",
                 req=["REQ-0002", "REQ-0005"],
                 detail={"id": pid, "attempt": 1, "reason": "no_account",
                         "from": src, "to": dst, "amount": amount})
            results.append({"id": pid, "status": "rejected", "reason": "no_account"})
            continue

        if amount > 1000:
            emit("M-APP", "PAY.REJECTED", "c-1", level="INFO",
                 req=["REQ-0003", "REQ-0005"],
                 detail={"id": pid, "attempt": 1, "reason": "limit",
                         "from": src, "to": dst, "amount": amount})
            results.append({"id": pid, "status": "rejected", "reason": "limit"})
            continue

        if accounts[src] < amount:
            emit("M-APP", "PAY.REJECTED", "c-1", level="INFO",
                 req=["REQ-0004", "REQ-0005"],
                 detail={"id": pid, "attempt": 1, "reason": "funds",
                         "from": src, "to": dst, "amount": amount,
                         "balance_from_before": accounts[src]})
            results.append({"id": pid, "status": "rejected", "reason": "funds"})
            continue

        accounts[src] = accounts[src] - amount
        accounts[dst] = accounts[dst] + amount
        emit("M-APP", "PAY.DONE", "c-1", level="INFO",
             req=["REQ-0003", "REQ-0004"],
             detail={"id": pid, "attempt": 1, "from": src, "to": dst,
                     "amount": amount, "balance_from_after": accounts[src]})
        results.append({"id": pid, "status": "done", "reason": None})

    return {"balances": accounts, "results": results}
>>>

<<<FILE scenario.json
[
  {
    "accounts": {"A": 100.0, "B": 0},
    "payments": [
      {"id": "p1", "from": "A", "to": "B", "amount": 10.5},
      {"id": "p1", "from": "A", "to": "B", "amount": 10.5},
      {"id": "p3", "from": "A", "to": "B", "amount": 1500},
      {"id": "p4", "from": "B", "to": "A", "amount": 20}
    ]
  },
  {
    "accounts": {"A": 100.0, "B": 0},
    "payments": [
      {"id": "nx1", "from": "X", "to": "B", "amount": 10},
      {"id": "nx2", "from": "A", "to": "Z", "amount": 10}
    ]
  },
  {
    "accounts": {"L1": 1000, "L2": 0},
    "payments": [
      {"id": "lim1", "from": "L1", "to": "L2", "amount": 1000}
    ]
  },
  {
    "accounts": {"F1": 5, "F2": 0},
    "payments": [
      {"id": "F0", "from": "F1", "to": "F2", "amount": 10},
      {"id": "F0", "from": "F1", "to": "F2", "amount": 10},
      {"id": "F1", "from": "F1", "to": "F2", "amount": 5}
    ]
  }
]
>>>

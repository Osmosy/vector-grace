<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 9287, "completion_tokens": 3276, "total_tokens": 12563, "prompt_tokens_details": {"cached_tokens": 5600}, "completion_tokens_details": {"reasoning_tokens": 722}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00235905, "allowance": 0.00235905, "tokens": {"input": 3687, "output": 3276, "reasoning": 722, "cache_read": 5600, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Повторный платёж с тем же id помечается как duplicate и не меняет остатки",
      "check": "test",
      "why_check": "Логирует duplicate для p1 и дважды фиксирует один и тот же баланс A (до и после повтора), применённых платежей с повторным id нет",
      "expect": [
        {"match": {"event": "APP.PAYMENT.DUPLICATE", "detail.id": "p1", "detail.attempt": 2}, "min": 1},
        {"match": {"event": "APP.BALANCE", "detail.id": "p1", "detail.account": "A", "detail.balance": 1989.5}, "min": 2},
        {"none": {"event": "APP.PAYMENT.APPLIED", "detail.attempt": {"gt": 1}}}
      ]
    },
    {
      "id": "C2",
      "text": "Повтор отклонённого платежа тоже не меняет остатки",
      "check": "test",
      "why_check": "Первый p8 отклонён (attempt 1), повтор — duplicate (attempt 2), применений p8 нет",
      "expect": [
        {"match": {"event": "APP.PAYMENT.REJECTED", "detail.id": "p8", "detail.attempt": 1}, "min": 1},
        {"match": {"event": "APP.PAYMENT.DUPLICATE", "detail.id": "p8", "detail.attempt": 2}, "min": 1},
        {"none": {"event": "APP.PAYMENT.APPLIED", "detail.id": "p8"}}
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "Платёж с несуществующего счёта отклоняется с причиной no_account",
      "check": "test",
      "why_check": "В логе есть rejected с reason=no_account и from=X, применённых платежей со счёта X нет",
      "expect": [
        {"match": {"event": "APP.PAYMENT.REJECTED", "detail.reason": "no_account", "detail.from": "X"}, "min": 1},
        {"none": {"event": "APP.PAYMENT.APPLIED", "detail.from": "X"}}
      ]
    },
    {
      "id": "C4",
      "text": "Платёж на несуществующий счёт отклоняется с причиной no_account",
      "check": "test",
      "why_check": "В логе есть rejected с reason=no_account и to=X, применённых платежей на счёт X нет",
      "expect": [
        {"match": {"event": "APP.PAYMENT.REJECTED", "detail.reason": "no_account", "detail.to": "X"}, "min": 1},
        {"none": {"event": "APP.PAYMENT.APPLIED", "detail.to": "X"}}
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C5",
      "text": "Платёж ровно на 1000 рублей проходит",
      "check": "test",
      "why_check": "В логе есть applied с amount=1000 (p4)",
      "expect": [
        {"match": {"event": "APP.PAYMENT.APPLIED", "detail.id": "p4", "detail.amount": 1000}, "min": 1}
      ]
    },
    {
      "id": "C6",
      "text": "Платёж больше 1000 рублей отклоняется с причиной limit",
      "check": "test",
      "why_check": "В логе есть rejected с reason=limit и amount=1001, применённых платежей больше 1000 нет",
      "expect": [
        {"match": {"event": "APP.PAYMENT.REJECTED", "detail.reason": "limit", "detail.amount": 1001}, "min": 1},
        {"none": {"event": "APP.PAYMENT.APPLIED", "detail.amount": {"gt": 1000}}}
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C7",
      "text": "Списание всей суммы до нуля возможно",
      "check": "test",
      "why_check": "Платёж q1 списывает у B ровно все 100 рублей до нуля и в логе есть applied с from_balance=0",
      "expect": [
        {"match": {"event": "APP.PAYMENT.APPLIED", "detail.id": "q1", "detail.from_balance": 0}, "min": 1}
      ]
    },
    {
      "id": "C8",
      "text": "При нехватке средств платёж отклоняется с причиной funds",
      "check": "test",
      "why_check": "Платёж p6 требует 1000 при балансе B=10.5; в логе есть rejected с reason=funds, from_balance=10.5 и amount=1000",
      "expect": [
        {"match": {"event": "APP.PAYMENT.REJECTED", "detail.reason": "funds", "detail.amount": 1000, "detail.from_balance": 10.5}, "min": 1},
        {"none": {"event": "APP.PAYMENT.APPLIED", "detail.id": "p6"}}
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C9",
      "text": "Отклонённый платёж не меняет остатки счетов",
      "check": "test",
      "why_check": "Отклонённый p6 фиксирует балансы после (10.5 и 1989.5), равные балансам до отклонения; применений p6 нет",
      "expect": [
        {"match": {"event": "APP.PAYMENT.REJECTED", "detail.id": "p6", "detail.stage": "after", "detail.from_balance": 10.5, "detail.to_balance": 1989.5}, "min": 1},
        {"none": {"event": "APP.PAYMENT.APPLIED", "detail.id": "p6"}}
      ]
    }
  ]
}
>>>

<<<FILE src/app.py
import itertools

from src.log import emit

_counter = itertools.count(1)


def _cid():
    return "c-{}".format(next(_counter))


def _emit(event, req, detail):
    emit("M-APP", event, _cid(), level="INFO", req=req, detail=detail)


def solve(data: dict) -> dict:
    accounts = dict(data.get("accounts", {}))
    results = []
    seen = set()

    for payment in data.get("payments", []):
        pid = payment.get("id")
        src = payment.get("from")
        dst = payment.get("to")
        amount = payment.get("amount")
        attempt = 2 if pid in seen else 1

        if pid in seen:
            _emit("APP.PAYMENT.DUPLICATE", ["REQ-0001"],
                  {"id": pid, "attempt": attempt, "from": src, "to": dst, "amount": amount})
            for acc in (src, dst):
                if acc in accounts:
                    _emit("APP.BALANCE", ["REQ-0001"],
                          {"id": pid, "stage": "after", "account": acc, "balance": accounts[acc]})
            results.append({"id": pid, "status": "duplicate", "reason": None})
            continue

        seen.add(pid)

        if src not in accounts or dst not in accounts:
            _emit("APP.PAYMENT.REJECTED", ["REQ-0002", "REQ-0005"],
                  {"id": pid, "attempt": attempt, "from": src, "to": dst, "amount": amount,
                   "reason": "no_account", "stage": "after",
                   "from_balance": accounts.get(src), "to_balance": accounts.get(dst)})
            results.append({"id": pid, "status": "rejected", "reason": "no_account"})
            continue

        if amount > 1000:
            _emit("APP.PAYMENT.REJECTED", ["REQ-0003", "REQ-0005"],
                  {"id": pid, "attempt": attempt, "from": src, "to": dst, "amount": amount,
                   "reason": "limit", "stage": "after",
                   "from_balance": accounts[src], "to_balance": accounts[dst]})
            results.append({"id": pid, "status": "rejected", "reason": "limit"})
            continue

        if accounts[src] < amount:
            _emit("APP.PAYMENT.REJECTED", ["REQ-0004", "REQ-0005"],
                  {"id": pid, "attempt": attempt, "from": src, "to": dst, "amount": amount,
                   "reason": "funds", "stage": "after",
                   "from_balance": accounts[src], "to_balance": accounts[dst]})
            results.append({"id": pid, "status": "rejected", "reason": "funds"})
            continue

        accounts[src] -= amount
        accounts[dst] += amount

        _emit("APP.PAYMENT.APPLIED", ["REQ-0003", "REQ-0004"],
              {"id": pid, "attempt": attempt, "from": src, "to": dst, "amount": amount,
               "stage": "after", "from_balance": accounts[src], "to_balance": accounts[dst]})
        _emit("APP.BALANCE", ["REQ-0001"],
              {"id": pid, "stage": "after", "account": src, "balance": accounts[src]})
        _emit("APP.BALANCE", ["REQ-0001"],
              {"id": pid, "stage": "after", "account": dst, "balance": accounts[dst]})
        results.append({"id": pid, "status": "done", "reason": None})

    return {"balances": accounts, "results": results}
>>>

<<<FILE scenario.json
[
  {
    "accounts": {"A": 2000.0, "B": 0},
    "payments": [
      {"id": "p1", "from": "A", "to": "B", "amount": 10.5},
      {"id": "p1", "from": "A", "to": "B", "amount": 10.5},
      {"id": "p2", "from": "X", "to": "B", "amount": 5.0},
      {"id": "p3", "from": "A", "to": "X", "amount": 5.0},
      {"id": "p6", "from": "B", "to": "A", "amount": 1000},
      {"id": "p4", "from": "A", "to": "B", "amount": 1000},
      {"id": "p5", "from": "A", "to": "B", "amount": 1001},
      {"id": "p8", "from": "X", "to": "B", "amount": 5.0},
      {"id": "p8", "from": "X", "to": "B", "amount": 5.0}
    ]
  },
  {
    "accounts": {"B": 100, "A": 0},
    "payments": [
      {"id": "q1", "from": "B", "to": "A", "amount": 100}
    ]
  }
]
>>>

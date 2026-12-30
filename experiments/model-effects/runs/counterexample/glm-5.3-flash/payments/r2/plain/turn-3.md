<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 4709, "completion_tokens": 3195, "total_tokens": 7904, "prompt_tokens_details": {"cached_tokens": 2240}, "completion_tokens_details": {"reasoning_tokens": 344}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00203505, "allowance": 0.00203505, "tokens": {"input": 2469, "output": 3195, "reasoning": 344, "cache_read": 2240, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Повторный платёж с уже встречавшимся id получает статус duplicate и не меняет остатки",
      "check": "test",
      "why_check": "В логе видно событие APP.PAYMENT.DUPLICATE и отсутствие списаний/зачислений по этому платежу",
      "expect": [
        {"match": {"event": "APP.PAYMENT.DUPLICATE", "detail.id": "p1"}, "min": 1},
        {"none": {"event": "APP.BALANCE.CHANGE", "detail.payment_id": "p1", "detail.payment_status": "duplicate"}}
      ]
    },
    {
      "id": "C2",
      "text": "Даже если первый платёж был отклонён, повтор с тем же id считается duplicate",
      "check": "test",
      "why_check": "Повтор отклонённого платежа помечается APP.PAYMENT.DUPLICATE, а не APP.PAYMENT.REJECTED",
      "expect": [
        {"match": {"event": "APP.PAYMENT.REJECTED", "detail.id": "p1", "detail.reason": "no_account"}, "min": 1},
        {"match": {"event": "APP.PAYMENT.DUPLICATE", "detail.id": "p1"}, "min": 1}
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "Платёж с несуществующего счёта отклоняется с причиной no_account",
      "check": "test",
      "why_check": "Событие APP.PAYMENT.REJECTED с detail.reason=no_account присутствует в логе",
      "expect": [
        {"match": {"event": "APP.PAYMENT.REJECTED", "detail.reason": "no_account", "detail.from": "X"}, "min": 1}
      ]
    },
    {
      "id": "C4",
      "text": "Платёж на несуществующий счёт отклоняется с причиной no_account",
      "check": "test",
      "why_check": "Событие APP.PAYMENT.REJECTED с detail.reason=no_account и detail.to=X присутствует в логе",
      "expect": [
        {"match": {"event": "APP.PAYMENT.REJECTED", "detail.reason": "no_account", "detail.to": "X"}, "min": 1}
      ]
    },
    {
      "id": "C5",
      "text": "При no_account остатки не меняются",
      "check": "test",
      "why_check": "Отсутствуют события APP.BALANCE.CHANGE, привязанные к отклонённому платежу",
      "expect": [
        {"match": {"event": "APP.PAYMENT.REJECTED", "detail.reason": "no_account"}, "min": 1},
        {"none": {"event": "APP.BALANCE.CHANGE", "detail.reason": "no_account"}}
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C6",
      "text": "Платёж ровно на 1000 рублей проходит",
      "check": "test",
      "why_check": "Событие APP.PAYMENT.DONE с detail.amount=1000 присутствует в логе",
      "expect": [
        {"match": {"event": "APP.PAYMENT.DONE", "detail.amount": 1000}, "min": 1}
      ]
    },
    {
      "id": "C7",
      "text": "Платёж больше 1000 рублей отклоняется с причиной limit",
      "check": "test",
      "why_check": "Событие APP.PAYMENT.REJECTED с detail.reason=limit и detail.amount>1000 присутствует в логе",
      "expect": [
        {"match": {"event": "APP.PAYMENT.REJECTED", "detail.reason": "limit", "detail.amount": {"gt": 1000}}, "min": 1}
      ]
    },
    {
      "id": "C8",
      "text": "Платёж на сумму больше 1000 не меняет остатки",
      "check": "test",
      "why_check": "Отсутствуют APP.BALANCE.CHANGE для платежей с суммой больше 1000",
      "expect": [
        {"none": {"event": "APP.BALANCE.CHANGE", "detail.amount": {"gt": 1000}}}
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C9",
      "text": "Списание всего остатка до нуля возможно",
      "check": "test",
      "why_check": "Событие APP.BALANCE.CHANGE, после которого баланс отправителя равен 0, присутствует в логе",
      "expect": [
        {"match": {"event": "APP.BALANCE.CHANGE", "detail.balance_after": 0}, "min": 1},
        {"match": {"event": "APP.PAYMENT.DONE", "detail.amount": {"gte": 0}}, "min": 1}
      ]
    },
    {
      "id": "C10",
      "text": "Платёж при недостатке средств отклоняется с причиной funds",
      "check": "test",
      "why_check": "Событие APP.PAYMENT.REJECTED с detail.reason=funds присутствует в логе",
      "expect": [
        {"match": {"event": "APP.PAYMENT.REJECTED", "detail.reason": "funds"}, "min": 1}
      ]
    },
    {
      "id": "C11",
      "text": "Платёж не приводит к отрицательному балансу",
      "check": "test",
      "why_check": "Отсутствуют APP.BALANCE.CHANGE с отрицательным balance_after",
      "expect": [
        {"none": {"event": "APP.BALANCE.CHANGE", "detail.balance_after": {"lt": 0}}}
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C12",
      "text": "Отклонённый платёж не меняет остатки",
      "check": "test",
      "why_check": "Для каждого APP.PAYMENT.REJECTED отсутствуют связанные APP.BALANCE.CHANGE",
      "expect": [
        {"match": {"event": "APP.PAYMENT.REJECTED"}, "min": 1},
        {"none": {"event": "APP.BALANCE.CHANGE", "detail.payment_status": "rejected"}}
      ]
    },
    {
      "id": "C13",
      "text": "Изменения баланса происходят только для платежей со статусом done",
      "check": "test",
      "why_check": "Каждое APP.BALANCE.CHANGE имеет detail.payment_status=done",
      "expect": [
        {"match": {"event": "APP.BALANCE.CHANGE", "detail.payment_status": "done"}, "min": 1},
        {"none": {"event": "APP.BALANCE.CHANGE", "detail.payment_status": {"in": ["rejected", "duplicate"]}}}
      ]
    }
  ]
}
>>>

<<<FILE src/app.py
import src.log as log


def solve(data: dict) -> dict:
    balances = dict(data.get("accounts", {}))
    seen_ids = set()
    results = []

    for payment in data.get("payments", []):
        pid = payment.get("id")
        src = payment.get("from")
        dst = payment.get("to")
        amount = payment.get("amount")

        if pid in seen_ids:
            log.emit("M-APP", "APP.PAYMENT.DUPLICATE", "c-1", level="INFO",
                     req=["REQ-0001"],
                     detail={"id": pid, "from": src, "to": dst,
                             "amount": amount, "payment_status": "duplicate"})
            results.append({"id": pid, "status": "duplicate", "reason": None})
            continue

        seen_ids.add(pid)

        if src not in balances or dst not in balances:
            log.emit("M-APP", "APP.PAYMENT.REJECTED", "c-1", level="INFO",
                     req=["REQ-0002"],
                     detail={"id": pid, "from": src, "to": dst,
                             "amount": amount, "reason": "no_account",
                             "payment_id": pid, "payment_status": "rejected"})
            results.append({"id": pid, "status": "rejected", "reason": "no_account"})
            continue

        if amount > 1000:
            log.emit("M-APP", "APP.PAYMENT.REJECTED", "c-1", level="INFO",
                     req=["REQ-0003"],
                     detail={"id": pid, "from": src, "to": dst,
                             "amount": amount, "reason": "limit",
                             "payment_id": pid, "payment_status": "rejected"})
            results.append({"id": pid, "status": "rejected", "reason": "limit"})
            continue

        if balances[src] < amount:
            log.emit("M-APP", "APP.PAYMENT.REJECTED", "c-1", level="INFO",
                     req=["REQ-0004"],
                     detail={"id": pid, "from": src, "to": dst,
                             "amount": amount, "reason": "funds",
                             "payment_id": pid, "payment_status": "rejected"})
            results.append({"id": pid, "status": "rejected", "reason": "funds"})
            continue

        balances[src] -= amount
        balances[dst] += amount
        log.emit("M-APP", "APP.PAYMENT.DONE", "c-1", level="INFO",
                 req=["REQ-0004"],
                 detail={"id": pid, "from": src, "to": dst,
                         "amount": amount, "payment_status": "done"})
        log.emit("M-APP", "APP.BALANCE.CHANGE", "c-1", level="INFO",
                 req=["REQ-0005"],
                 detail={"id": pid, "payment_id": pid, "account": src,
                         "amount": amount, "balance_after": balances[src],
                         "payment_status": "done"})
        log.emit("M-APP", "APP.BALANCE.CHANGE", "c-1", level="INFO",
                 req=["REQ-0005"],
                 detail={"id": pid, "payment_id": pid, "account": dst,
                         "amount": amount, "balance_after": balances[dst],
                         "payment_status": "done"})
        results.append({"id": pid, "status": "done", "reason": None})

    return {"balances": balances, "results": results}
>>>

<<<FILE scenario.json
[
  {
    "accounts": {"A": 100.0, "B": 0},
    "payments": [
      {"id": "p1", "from": "A", "to": "B", "amount": 10.5}
    ]
  },
  {
    "accounts": {"A": 100.0, "B": 0},
    "payments": [
      {"id": "p1", "from": "A", "to": "B", "amount": 10.5},
      {"id": "p1", "from": "A", "to": "B", "amount": 10.5}
    ]
  },
  {
    "accounts": {"A": 100.0},
    "payments": [
      {"id": "p1", "from": "A", "to": "X", "amount": 5.0},
      {"id": "p1", "from": "A", "to": "B", "amount": 5.0}
    ]
  },
  {
    "accounts": {"A": 100.0, "B": 50.0},
    "payments": [
      {"id": "r1", "from": "X", "to": "B", "amount": 5.0},
      {"id": "r2", "from": "A", "to": "X", "amount": 5.0}
    ]
  },
  {
    "accounts": {"A": 2000.0, "B": 0},
    "payments": [
      {"id": "l1", "from": "A", "to": "B", "amount": 1000},
      {"id": "l2", "from": "A", "to": "B", "amount": 1000.01}
    ]
  },
  {
    "accounts": {"A": 30.0, "B": 0},
    "payments": [
      {"id": "z1", "from": "A", "to": "B", "amount": 30.0},
      {"id": "f1", "from": "A", "to": "B", "amount": 1.0}
    ]
  }
]
>>>

# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи payments</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes>APP.BALANCE APP.PAYMENT.APPLIED APP.PAYMENT.DUPLICATE APP.PAYMENT.REJECTED</log-codes>
# </module-contract>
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

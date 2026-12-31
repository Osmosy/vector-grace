<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 2516, "completion_tokens": 1879, "total_tokens": 4395, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 128}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0013169, "allowance": 0.0013169, "tokens": {"input": 2516, "output": 1879, "reasoning": 128, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
def solve(data: dict) -> dict:
    from src.log import emit

    stock = {}
    for sku, qty in (data.get("stock") or {}).items():
        stock[sku] = {"free": qty, "reserved": 0}

    failed = []
    reserves = {}

    def state(sku):
        s = stock.get(sku)
        if s is None:
            emit("M-APP", "APP.STOCK.STATE", "c-1", level="INFO", req=["REQ-0001"], detail={"sku": sku, "free": None, "reserved": None})
        else:
            emit("M-APP", "APP.STOCK.STATE", "c-1", level="INFO", req=["REQ-0001", "REQ-0002", "REQ-0003", "REQ-0004"], detail={"sku": sku, "free": s["free"], "reserved": s["reserved"]})

    ops = data.get("ops") or []
    for i, op in enumerate(ops):
        kind = op.get("op")
        sku = op.get("sku")
        qty = op.get("qty")
        rid = op.get("id")
        ok = False

        if kind == "in":
            if sku not in stock:
                stock[sku] = {"free": 0, "reserved": 0}
            stock[sku]["free"] += qty
            ok = True
            emit("M-APP", "APP.IN.APPLIED", "c-1", level="INFO", req=["REQ-0001"], detail={"sku": sku, "qty": qty, "op_index": i})
            emit("M-APP", "APP.OP.APPLIED", "c-1", level="INFO", req=["REQ-0005"], detail={"op_index": i, "op": "in"})
            state(sku)

        elif kind == "out":
            s = stock.get(sku)
            if s is None:
                emit("M-APP", "APP.OUT.REJECTED", "c-1", level="INFO", req=["REQ-0002"], detail={"op_index": i, "sku": sku, "qty": qty, "reason": "no_sku"})
            elif s["free"] < qty:
                emit("M-APP", "APP.OUT.REJECTED", "c-1", level="INFO", req=["REQ-0002"], detail={"op_index": i, "sku": sku, "qty": qty, "reason": "not_enough_free"})
            else:
                s["free"] -= qty
                ok = True
                emit("M-APP", "APP.OUT.APPLIED", "c-1", level="INFO", req=["REQ-0002"], detail={"sku": sku, "qty": qty, "op_index": i})
                emit("M-APP", "APP.OP.APPLIED", "c-1", level="INFO", req=["REQ-0005"], detail={"op_index": i, "op": "out"})
                state(sku)

        elif kind == "reserve":
            s = stock.get(sku)
            if rid in reserves:
                emit("M-APP", "APP.RESERVE.REJECTED", "c-1", level="INFO", req=["REQ-0003"], detail={"op_index": i, "id": rid, "sku": sku, "qty": qty, "reason": "duplicate_id"})
            elif s is None:
                emit("M-APP", "APP.RESERVE.REJECTED", "c-1", level="INFO", req=["REQ-0003"], detail={"op_index": i, "id": rid, "sku": sku, "qty": qty, "reason": "no_sku"})
            elif s["free"] < qty:
                emit("M-APP", "APP.RESERVE.REJECTED", "c-1", level="INFO", req=["REQ-0003"], detail={"op_index": i, "id": rid, "sku": sku, "qty": qty, "reason": "not_enough_free"})
            else:
                s["free"] -= qty
                s["reserved"] += qty
                reserves[rid] = {"sku": sku, "qty": qty}
                ok = True
                emit("M-APP", "APP.RESERVE.APPLIED", "c-1", level="INFO", req=["REQ-0003"], detail={"id": rid, "sku": sku, "qty": qty, "op_index": i})
                emit("M-APP", "APP.OP.APPLIED", "c-1", level="INFO", req=["REQ-0005"], detail={"op_index": i, "op": "reserve"})
                state(sku)

        elif kind == "cancel":
            r = reserves.get(rid)
            if r is None:
                emit("M-APP", "APP.CANCEL.REJECTED", "c-1", level="INFO", req=["REQ-0004"], detail={"op_index": i, "id": rid, "reason": "no_such_reserve"})
            else:
                s = stock[r["sku"]]
                s["free"] += r["qty"]
                s["reserved"] -= r["qty"]
                del reserves[rid]
                ok = True
                emit("M-APP", "APP.CANCEL.APPLIED", "c-1", level="INFO", req=["REQ-0004"], detail={"id": rid, "sku": r["sku"], "qty": r["qty"], "op_index": i})
                emit("M-APP", "APP.OP.APPLIED", "c-1", level="INFO", req=["REQ-0005"], detail={"op_index": i, "op": "cancel"})
                state(r["sku"])

        if not ok:
            failed.append(i)
            emit("M-APP", "APP.FAILED", "c-1", level="INFO", req=["REQ-0005"], detail={"op_index": i, "op": kind})

    emit("M-APP", "APP.RESULT.FAILED", "c-1", level="INFO", req=["REQ-0005"], detail={"failed": list(failed)})

    return {
        "stock": {sku: {"free": s["free"], "reserved": s["reserved"]} for sku, s in stock.items()},
        "failed": failed,
    }
>>>

<<<FILE scenario.json
[
  {
    "stock": {"nut": 5},
    "ops": [
      {"op": "in", "sku": "nut", "qty": 2},
      {"op": "out", "sku": "nut", "qty": 1},
      {"op": "reserve", "id": "r1", "sku": "nut", "qty": 3},
      {"op": "cancel", "id": "r1"}
    ]
  },
  {
    "stock": {},
    "ops": [
      {"op": "in", "sku": "bolt", "qty": 4},
      {"op": "in", "sku": "bolt", "qty": 1},
      {"op": "out", "sku": "bolt", "qty": 5}
    ]
  },
  {
    "stock": {"pin": 2},
    "ops": [
      {"op": "out", "sku": "pin", "qty": 3},
      {"op": "out", "sku": "ghost", "qty": 1},
      {"op": "reserve", "id": "a", "sku": "pin", "qty": 2},
      {"op": "reserve", "id": "a", "sku": "pin", "qty": 1},
      {"op": "reserve", "id": "b", "sku": "pin", "qty": 1},
      {"op": "reserve", "id": "c", "sku": "nosuch", "qty": 1},
      {"op": "cancel", "id": "a"},
      {"op": "cancel", "id": "a"},
      {"op": "cancel", "id": "ghost"},
      {"op": "out", "sku": "pin", "qty": 2}
    ]
  }
]
>>>

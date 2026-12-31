<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 2906, "completion_tokens": 4510, "total_tokens": 7416, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 2944}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0026909, "allowance": 0.0026909, "tokens": {"input": 2906, "output": 4510, "reasoning": 2944, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
import copy


def compute(data):
    stock = {sku: {"free": qty, "reserved": 0} for sku, qty in data.get("stock", {}).items()}
    reserves = {}
    failed = []
    for i, op in enumerate(data.get("ops", [])):
        kind = op["op"]
        sku = op.get("sku")
        qty = op.get("qty")
        rec = stock.get(sku)
        ok = True
        reason = None
        if kind == "in":
            if rec is None:
                stock[sku] = {"free": qty, "reserved": 0}
            else:
                rec["free"] += qty
        elif kind == "out":
            if rec is None:
                ok, reason = False, "no_sku"
            elif rec["free"] < qty:
                ok, reason = False, "insufficient"
            else:
                rec["free"] -= qty
        elif kind == "reserve":
            rid = op["id"]
            if rec is None:
                ok, reason = False, "no_sku"
            elif rec["free"] < qty:
                ok, reason = False, "insufficient"
            elif rid in reserves:
                ok, reason = False, "duplicate_id"
            else:
                rec["free"] -= qty
                rec["reserved"] += qty
                reserves[rid] = {"sku": sku, "qty": qty}
        elif kind == "cancel":
            rid = op["id"]
            if rid not in reserves:
                ok, reason = False, "no_reserve"
            else:
                rec = stock[reserves[rid]["sku"]]
                rec["free"] += reserves[rid]["qty"]
                rec["reserved"] -= reserves[rid]["qty"]
                del reserves[rid]
        if not ok:
            failed.append(i)
    return {"stock": stock, "failed": failed}


def prove(data, result):
    from src.log import emit

    stock = copy.deepcopy(data.get("stock", {}))
    reserves = {}
    failed = []
    created_seq = {}

    for i, op in enumerate(data.get("ops", [])):
        kind = op["op"]
        sku = op.get("sku")
        qty = op.get("qty")
        rec = stock.get(sku)
        ok = True
        reason = None
        if kind == "in":
            created = rec is None
            if created:
                stock[sku] = {"free": qty, "reserved": 0}
            else:
                rec["free"] += qty
            emit("M-APP", "APP.STOCK.IN", "C1", level="INFO", req=["REQ-0001"],
                 detail={"sku": sku, "qty": qty, "free_after": stock[sku]["free"],
                         "created": created})
        elif kind == "out":
            if rec is None:
                ok, reason = False, "no_sku"
            elif rec["free"] < qty:
                ok, reason = False, "insufficient"
            else:
                rec["free"] -= qty
        elif kind == "reserve":
            rid = op["id"]
            if rec is None:
                ok, reason = False, "no_sku"
            elif rec["free"] < qty:
                ok, reason = False, "insufficient"
            elif rid in reserves:
                ok, reason = False, "duplicate_id"
            else:
                rec["free"] -= qty
                rec["reserved"] += qty
                reserves[rid] = {"sku": sku, "qty": qty}
        elif kind == "cancel":
            rid = op["id"]
            if rid not in reserves:
                ok, reason = False, "no_reserve"
            else:
                rec = stock[reserves[rid]["sku"]]
                rec["free"] += reserves[rid]["qty"]
                rec["reserved"] -= reserves[rid]["qty"]
                del reserves[rid]

        if kind == "out" and ok:
            emit("M-APP", "APP.STOCK.OUT", "C3", level="INFO", req=["REQ-0002"],
                 detail={"sku": sku, "free_after": rec["free"], "reserved_after": rec["reserved"]})
        if kind == "reserve" and ok:
            rid = op["id"]
            created_seq[rid] = created_seq.get(rid, 0) + 1
            emit("M-APP", "APP.RESERVE.CREATED", "C7", level="INFO", req=["REQ-0003"],
                 detail={"id": rid, "sku": sku, "qty": qty, "free_after": rec["free"],
                         "reserved_after": rec["reserved"], "seq": created_seq[rid]})
        if kind == "cancel" and ok:
            emit("M-APP", "APP.RESERVE.CANCELLED", "C11", level="INFO", req=["REQ-0004"],
                 detail={"id": op["id"], "free_after": rec["free"], "reserved_after": rec["reserved"]})
        if not ok:
            failed.append(i)
            emit("M-APP", "APP.OP.FAILED", "C13", level="INFO", req=["REQ-0002", "REQ-0003", "REQ-0004", "REQ-0005"],
                 detail={"index": i, "op": kind, "reason": reason})
        else:
            emit("M-APP", "APP.OP.APPLIED", "C13", level="INFO", req=["REQ-0005"],
                 detail={"index": i, "op": kind, "failed": False})

    stock_matches = result["stock"] == stock
    failed_matches = result["failed"] == failed
    emit("M-APP", "APP.RESULT.VERIFIED", "C13", level="INFO", req=["REQ-0005"],
         detail={"stock_matches": stock_matches, "failed_matches": failed_matches})


def solve(data):
    result = compute(data)
    prove(data, result)
    return result
>>>

<<<FILE scenario.json
[
  {
    "stock": {"nut": 5},
    "ops": [
      {"op": "out", "sku": "ghost", "qty": 1},
      {"op": "out", "sku": "nut", "qty": 10},
      {"op": "reserve", "id": "rx", "sku": "nut", "qty": 10},
      {"op": "reserve", "id": "ry", "sku": "ghost", "qty": 1},
      {"op": "in", "sku": "nut", "qty": 2},
      {"op": "in", "sku": "box", "qty": 3},
      {"op": "out", "sku": "nut", "qty": 1},
      {"op": "reserve", "id": "r1", "sku": "nut", "qty": 3},
      {"op": "cancel", "id": "r1"},
      {"op": "out", "sku": "nut", "qty": 6},
      {"op": "reserve", "id": "r1", "sku": "nut", "qty": 1},
      {"op": "cancel", "id": "r1"},
      {"op": "cancel", "id": "zz"}
    ]
  }
]
>>>

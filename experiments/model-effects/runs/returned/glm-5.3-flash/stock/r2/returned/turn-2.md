<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 3494, "completion_tokens": 5178, "total_tokens": 8672, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 2874}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0031131, "allowance": 0.0031131, "tokens": {"input": 3494, "output": 5178, "reasoning": 2874, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from src.log import emit


def compute(data):
    stock = {}
    for sku, qty in data.get("stock", {}).items():
        stock[sku] = {"free": qty, "reserved": 0}
    failed = []
    for i, op in enumerate(data.get("ops", [])):
        kind = op.get("op")
        sku = op.get("sku")
        if kind == "in":
            qty = op["qty"]
            item = stock.setdefault(sku, {"free": 0, "reserved": 0})
            item["free"] += qty
        elif kind == "out":
            qty = op["qty"]
            item = stock.get(sku)
            if item is None:
                failed.append(i)
            elif item["free"] < qty:
                failed.append(i)
            else:
                item["free"] -= qty
        elif kind == "reserve":
            rid = op["id"]
            qty = op["qty"]
            item = stock.get(sku)
            if item is None:
                failed.append(i)
            elif item["free"] < qty:
                failed.append(i)
            elif _active(data, i, rid):
                failed.append(i)
            else:
                item["free"] -= qty
                item["reserved"] += qty
        elif kind == "cancel":
            rid = op["id"]
            res = _active_reservation(data, i, rid)
            if res is None:
                failed.append(i)
            else:
                item = stock[res["sku"]]
                item["reserved"] -= res["qty"]
                item["free"] += res["qty"]
    return {"stock": stock, "failed": failed}


def _active(data, upto, rid):
    return _active_reservation(data, upto, rid) is not None


def _active_reservation(data, upto, rid):
    active = {}
    for i, op in enumerate(data.get("ops", [])):
        if i >= upto:
            break
        if op.get("op") == "reserve" and op.get("id") == rid:
            active[rid] = {"sku": op["sku"], "qty": op["qty"]}
        elif op.get("op") == "cancel" and op.get("id") == rid:
            active.pop(rid, None)
    return active.get(rid)


def prove(data, result):
    stock = {sku: {"free": q, "reserved": 0} for sku, q in data.get("stock", {}).items()}
    initial = set(stock)
    failed = []
    active = {}
    cancelled = set()
    for i, op in enumerate(data.get("ops", [])):
        kind = op.get("op")
        sku = op.get("sku")
        if kind == "in":
            qty = op["qty"]
            item = stock.setdefault(sku, {"free": 0, "reserved": 0})
            before = item["free"] - qty
            emit("M-APP", "APP.IN.OK", "C1", level="INFO", req=["REQ-0001"],
                 detail={"sku": sku, "qty": qty, "free_before": before,
                         "free_after": item["free"], "new_sku": sku not in initial})
        elif kind == "out":
            qty = op["qty"]
            item = stock.get(sku)
            if item is None:
                failed.append(i)
                emit("M-APP", "APP.OP.FAILED", "C6", level="INFO", req=["REQ-0002", "REQ-0005"],
                     detail={"index": i, "op": "out", "sku": sku, "reason": "NO_SKU", "free_after": 0})
            elif item["free"] < qty:
                failed.append(i)
                emit("M-APP", "APP.OP.FAILED", "C5", level="INFO", req=["REQ-0002", "REQ-0005"],
                     detail={"index": i, "op": "out", "sku": sku, "qty": qty, "reason": "NO_FREE",
                             "free_after": 0})
            else:
                before = item["free"]
                rb = item["reserved"]
                item["free"] -= qty
                emit("M-APP", "APP.OUT.OK", "C3", level="INFO", req=["REQ-0002"],
                     detail={"sku": sku, "qty": qty, "free_before": before, "free_after": item["free"],
                             "reserved_before": rb, "reserved_after": item["reserved"]})
        elif kind == "reserve":
            rid = op["id"]
            qty = op["qty"]
            item = stock.get(sku)
            if item is None:
                failed.append(i)
                emit("M-APP", "APP.OP.FAILED", "C10", level="INFO", req=["REQ-0003", "REQ-0005"],
                     detail={"index": i, "op": "reserve", "sku": sku, "reason": "NO_SKU", "free_after": 0})
            elif item["free"] < qty:
                failed.append(i)
                emit("M-APP", "APP.OP.FAILED", "C8", level="INFO", req=["REQ-0003", "REQ-0005"],
                     detail={"index": i, "op": "reserve", "sku": sku, "qty": qty, "reason": "NO_FREE",
                             "free_after": 0})
            elif rid in active:
                failed.append(i)
                emit("M-APP", "APP.OP.FAILED", "C9", level="INFO", req=["REQ-0003", "REQ-0005"],
                     detail={"index": i, "op": "reserve", "id": rid, "reason": "DUP_ID", "free_after": 0})
            else:
                before = item["free"]
                item["free"] -= qty
                item["reserved"] += qty
                active[rid] = {"sku": sku, "qty": qty}
                emit("M-APP", "APP.RESERVE.OK", "C7", level="INFO", req=["REQ-0003"],
                     detail={"id": rid, "sku": sku, "qty": qty, "free_before": before,
                             "free_after": item["free"], "reused_id": rid in cancelled})
                cancelled.discard(rid)
        elif kind == "cancel":
            rid = op["id"]
            res = active.get(rid)
            if res is None:
                failed.append(i)
                emit("M-APP", "APP.OP.FAILED", "C12", level="INFO", req=["REQ-0004", "REQ-0005"],
                     detail={"index": i, "op": "cancel", "id": rid, "reason": "NO_RESERVE", "free_after": 0})
            else:
                item = stock[res["sku"]]
                rb = item["reserved"]
                item["reserved"] -= res["qty"]
                item["free"] += res["qty"]
                del active[rid]
                cancelled.add(rid)
                emit("M-APP", "APP.CANCEL.OK", "C11", level="INFO", req=["REQ-0004"],
                     detail={"id": rid, "sku": res["sku"], "qty": res["qty"],
                             "free_before": item["free"] - res["qty"], "free_after": item["free"],
                             "reserved_before": rb, "reserved_after": item["reserved"]})
    for sku, item in sorted(stock.items()):
        emit("M-APP", "APP.STOCK.FINAL", "C2", level="INFO", req=["REQ-0001"],
             detail={"sku": sku, "free": item["free"], "reserved": item["reserved"]})
    for rid, res in sorted(active.items()):
        emit("M-APP", "APP.RESERVE.ACTIVE", "C9", level="INFO", req=["REQ-0003"],
             detail={"id": rid, "sku": res["sku"], "qty": res["qty"], "count": 1})
    emit("M-APP", "APP.FAILED.LIST", "C14", level="INFO", req=["REQ-0005"],
         detail={"indices": failed, "sorted": failed == sorted(failed)})
    if result.get("stock") != stock or result.get("failed") != failed:
        raise AssertionError("result does not match recomputation")


def solve(data):
    result = compute(data)
    prove(data, result)
    return result
>>>

<<<FILE scenario.json
[
  {"stock": {"b": 3, "a": 5}, "ops": [{"op": "in", "sku": "c", "qty": 2}, {"op": "out", "sku": "b", "qty": 3}, {"op": "out", "sku": "a", "qty": 7}]},
  {"stock": {}, "ops": [{"op": "out", "sku": "x", "qty": 1}]},
  {"stock": {"n": 5}, "ops": [{"op": "reserve", "id": "r1", "sku": "n", "qty": 3}]},
  {"stock": {"n": 2}, "ops": [{"op": "reserve", "id": "r1", "sku": "n", "qty": 3}]},
  {"stock": {"n": 5}, "ops": [{"op": "reserve", "id": "r1", "sku": "n", "qty": 2}, {"op": "reserve", "id": "r1", "sku": "n", "qty": 1}]},
  {"stock": {}, "ops": [{"op": "reserve", "id": "r1", "sku": "x", "qty": 1}]},
  {"stock": {"n": 5}, "ops": [{"op": "reserve", "id": "r1", "sku": "n", "qty": 2}, {"op": "cancel", "id": "r1"}]},
  {"stock": {"n": 5}, "ops": [{"op": "cancel", "id": "r1"}]},
  {"stock": {"n": 5}, "ops": [{"op": "reserve", "id": "r1", "sku": "n", "qty": 2}, {"op": "cancel", "id": "r1"}, {"op": "reserve", "id": "r1", "sku": "n", "qty": 2}]},
  {"stock": {"n": 5}, "ops": [{"op": "out", "sku": "n", "qty": 9}, {"op": "cancel", "id": "zz"}]}
]
>>>

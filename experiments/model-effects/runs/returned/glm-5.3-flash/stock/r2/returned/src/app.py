# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи stock</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes>APP.CANCEL.OK APP.FAILED.LIST APP.IN.OK APP.OP.FAILED APP.OUT.OK APP.RESERVE.ACTIVE APP.RESERVE.OK APP.STOCK.FINAL</log-codes>
# </module-contract>
from src.log import emit


def compute(data):
    stock = {}
    for sku, qty in data.get("stock", {}).items():
        stock[sku] = {"free": qty, "reserved": 0}
    failed = []
    active = {}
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
            elif rid in active:
                failed.append(i)
            else:
                item["free"] -= qty
                item["reserved"] += qty
                active[rid] = {"sku": sku, "qty": qty}
        elif kind == "cancel":
            rid = op["id"]
            res = active.get(rid)
            if res is None:
                failed.append(i)
            else:
                item = stock[res["sku"]]
                item["reserved"] -= res["qty"]
                item["free"] += res["qty"]
                del active[rid]
    return {"stock": stock, "failed": failed}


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
            before = item["free"]
            item["free"] += qty
            emit("M-APP", "APP.IN.OK", "C1", level="INFO", req=["REQ-0001"],
                 detail={"sku": sku, "qty": qty, "free_before": before,
                         "free_after": item["free"], "new_sku": sku not in initial})
        elif kind == "out":
            qty = op["qty"]
            item = stock.get(sku)
            if item is None:
                failed.append(i)
                emit("M-APP", "APP.OP.FAILED", "C6", level="INFO", req=["REQ-0002", "REQ-0005"],
                     detail={"index": i, "op": "out", "sku": sku, "reason": "NO_SKU"})
            elif item["free"] < qty:
                failed.append(i)
                emit("M-APP", "APP.OP.FAILED", "C5", level="INFO", req=["REQ-0002", "REQ-0005"],
                     detail={"index": i, "op": "out", "sku": sku, "qty": qty, "reason": "NO_FREE"})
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
                     detail={"index": i, "op": "reserve", "sku": sku, "reason": "NO_SKU"})
            elif item["free"] < qty:
                failed.append(i)
                emit("M-APP", "APP.OP.FAILED", "C8", level="INFO", req=["REQ-0003", "REQ-0005"],
                     detail={"index": i, "op": "reserve", "sku": sku, "qty": qty, "reason": "NO_FREE"})
            elif rid in active:
                failed.append(i)
                emit("M-APP", "APP.OP.FAILED", "C9", level="INFO", req=["REQ-0003", "REQ-0005"],
                     detail={"index": i, "op": "reserve", "id": rid, "reason": "DUP_ID"})
            else:
                before = item["free"]
                rb = item["reserved"]
                item["free"] -= qty
                item["reserved"] += qty
                active[rid] = {"sku": sku, "qty": qty}
                emit("M-APP", "APP.RESERVE.OK", "C7", level="INFO", req=["REQ-0003"],
                     detail={"id": rid, "sku": sku, "qty": qty, "free_before": before,
                             "free_after": item["free"], "reserved_before": rb,
                             "reserved_after": item["reserved"], "reused_id": rid in cancelled})
                cancelled.discard(rid)
        elif kind == "cancel":
            rid = op["id"]
            res = active.get(rid)
            if res is None:
                failed.append(i)
                emit("M-APP", "APP.OP.FAILED", "C12", level="INFO", req=["REQ-0004", "REQ-0005"],
                     detail={"index": i, "op": "cancel", "id": rid, "reason": "NO_RESERVE"})
            else:
                item = stock[res["sku"]]
                before = item["free"]
                rb = item["reserved"]
                item["reserved"] -= res["qty"]
                item["free"] += res["qty"]
                del active[rid]
                cancelled.add(rid)
                emit("M-APP", "APP.CANCEL.OK", "C11", level="INFO", req=["REQ-0004"],
                     detail={"id": rid, "sku": res["sku"], "qty": res["qty"],
                             "free_before": before, "free_after": item["free"],
                             "reserved_before": rb, "reserved_after": item["reserved"]})
    for sku in sorted(stock):
        item = stock[sku]
        emit("M-APP", "APP.STOCK.FINAL", "C2", level="INFO", req=["REQ-0001"],
             detail={"sku": sku, "free": item["free"], "reserved": item["reserved"]})
    for rid in sorted(active):
        res = active[rid]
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

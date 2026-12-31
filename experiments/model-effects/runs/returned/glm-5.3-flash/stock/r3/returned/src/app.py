# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи stock</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes>APP.CANCEL.APPLIED APP.IN.APPLIED APP.OP.REJECTED APP.OUT.APPLIED APP.RESERVE.APPLIED</log-codes>
# </module-contract>
from src.log import emit


def compute(data):
    stock = {sku: {"free": q, "reserved": 0} for sku, q in data.get("stock", {}).items()}
    active = {}
    failed = []
    for i, op in enumerate(data.get("ops", [])):
        o = op["op"]
        if o == "in":
            s = stock.setdefault(op["sku"], {"free": 0, "reserved": 0})
            s["free"] += op["qty"]
        elif o == "out":
            s = stock.get(op["sku"])
            if s is None or s["free"] < op["qty"]:
                failed.append(i)
            else:
                s["free"] -= op["qty"]
        elif o == "reserve":
            rid = op["id"]
            s = stock.get(op["sku"])
            if rid in active or s is None or s["free"] < op["qty"]:
                failed.append(i)
            else:
                s["free"] -= op["qty"]
                s["reserved"] += op["qty"]
                active[rid] = (op["sku"], op["qty"])
        elif o == "cancel":
            rid = op["id"]
            if rid not in active:
                failed.append(i)
            else:
                sku, qty = active.pop(rid)
                s = stock[sku]
                s["reserved"] -= qty
                s["free"] += qty
    return {"stock": stock, "failed": failed}


def prove(data, result):
    stock = {sku: {"free": q, "reserved": 0} for sku, q in data.get("stock", {}).items()}
    active = {}
    for i, op in enumerate(data.get("ops", [])):
        o = op["op"]
        cid = "c-%d" % i
        if o == "in":
            s = stock.setdefault(op["sku"], {"free": 0, "reserved": 0})
            before = s["free"]
            s["free"] += op["qty"]
            emit("M-APP", "APP.IN.APPLIED", cid, level="INFO", req=["REQ-0001"],
                 detail={"index": i, "sku": op["sku"], "qty": op["qty"],
                         "free_before": before, "free_after": s["free"],
                         "delta": op["qty"]})
        elif o == "out":
            s = stock.get(op["sku"])
            if s is None:
                emit("M-APP", "APP.OP.REJECTED", cid, level="INFO", req=["REQ-0002", "REQ-0005"],
                     detail={"index": i, "op": "out", "sku": op["sku"], "qty": op["qty"],
                             "reason": "no_sku"})
            elif s["free"] < op["qty"]:
                emit("M-APP", "APP.OP.REJECTED", cid, level="INFO", req=["REQ-0002", "REQ-0005"],
                     detail={"index": i, "op": "out", "sku": op["sku"], "qty": op["qty"],
                             "reason": "insufficient_free"})
            else:
                fb, rb = s["free"], s["reserved"]
                s["free"] -= op["qty"]
                emit("M-APP", "APP.OUT.APPLIED", cid, level="INFO", req=["REQ-0002"],
                     detail={"index": i, "sku": op["sku"], "qty": op["qty"],
                             "free_before": fb, "free_after": s["free"],
                             "free_delta": -op["qty"],
                             "reserved_before": rb, "reserved_after": s["reserved"],
                             "reserved_delta": 0})
        elif o == "reserve":
            rid = op["id"]
            s = stock.get(op["sku"])
            if rid in active:
                emit("M-APP", "APP.OP.REJECTED", cid, level="INFO", req=["REQ-0003", "REQ-0005"],
                     detail={"index": i, "op": "reserve", "id": rid, "sku": op["sku"],
                             "qty": op["qty"], "reason": "duplicate_id"})
            elif s is None:
                emit("M-APP", "APP.OP.REJECTED", cid, level="INFO", req=["REQ-0003", "REQ-0005"],
                     detail={"index": i, "op": "reserve", "id": rid, "sku": op["sku"],
                             "qty": op["qty"], "reason": "no_sku"})
            elif s["free"] < op["qty"]:
                emit("M-APP", "APP.OP.REJECTED", cid, level="INFO", req=["REQ-0003", "REQ-0005"],
                     detail={"index": i, "op": "reserve", "id": rid, "sku": op["sku"],
                             "qty": op["qty"], "reason": "insufficient_free"})
            else:
                fb, rb = s["free"], s["reserved"]
                s["free"] -= op["qty"]
                s["reserved"] += op["qty"]
                active[rid] = (op["sku"], op["qty"])
                emit("M-APP", "APP.RESERVE.APPLIED", cid, level="INFO", req=["REQ-0003"],
                     detail={"index": i, "id": rid, "sku": op["sku"], "qty": op["qty"],
                             "free_before": fb, "free_after": s["free"],
                             "free_delta": -op["qty"],
                             "reserved_before": rb, "reserved_after": s["reserved"],
                             "reserved_delta": op["qty"]})
        elif o == "cancel":
            rid = op["id"]
            if rid not in active:
                emit("M-APP", "APP.OP.REJECTED", cid, level="INFO", req=["REQ-0004", "REQ-0005"],
                     detail={"index": i, "op": "cancel", "id": rid, "reason": "unknown_id"})
            else:
                sku, qty = active.pop(rid)
                s = stock[sku]
                fb, rb = s["free"], s["reserved"]
                s["reserved"] -= qty
                s["free"] += qty
                emit("M-APP", "APP.CANCEL.APPLIED", cid, level="INFO", req=["REQ-0004"],
                     detail={"index": i, "id": rid, "sku": sku, "qty": qty,
                             "free_before": fb, "free_after": s["free"],
                             "free_delta": qty,
                             "reserved_before": rb, "reserved_after": s["reserved"],
                             "reserved_delta": -qty})


def solve(data):
    result = compute(data)
    prove(data, result)
    return result

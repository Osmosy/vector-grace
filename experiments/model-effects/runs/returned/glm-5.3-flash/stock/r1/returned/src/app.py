# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи stock</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes>APP.OP.APPLIED APP.OP.FAILED APP.RESERVE.CANCELLED APP.RESERVE.CREATED APP.RESULT.VERIFIED APP.STOCK.IN APP.STOCK.OUT</log-codes>
# </module-contract>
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

    stock = {sku: {"free": qty, "reserved": 0} for sku, qty in data.get("stock", {}).items()}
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

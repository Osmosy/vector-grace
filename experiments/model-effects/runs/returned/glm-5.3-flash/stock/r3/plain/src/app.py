# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи stock</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes>APP.CANCEL APP.IN APP.OP_DONE APP.OUT APP.REJECT APP.RESERVE APP.RESULT APP.STOCK_ADDED</log-codes>
# </module-contract>
from src.log import emit


def solve(data: dict) -> dict:
    stock = {}
    for sku, qty in data.get("stock", {}).items():
        stock[sku] = {"free": qty, "reserved": 0, "reserves": []}
    failed = []

    def reject(index, op, reason, **extra):
        detail = {"index": index, "op": op, "reason": reason, "accepted": False}
        detail.update(extra)
        emit("M-APP", "APP.REJECT", "c-reject", level="INFO",
             req=["REQ-0002", "REQ-0003", "REQ-0004", "REQ-0005"], detail=detail)
        failed.append(index)

    def done(index, op):
        emit("M-APP", "APP.OP_DONE", "c-done", level="INFO", req=["REQ-0005"],
             detail={"index": index, "op": op, "accepted": True})

    for i, op in enumerate(data.get("ops", [])):
        kind = op.get("op")
        sku = op.get("sku")
        qty = op.get("qty")
        if kind == "in":
            if sku in stock:
                free_before = stock[sku]["free"]
            else:
                free_before = 0
                emit("M-APP", "APP.STOCK_ADDED", "c-add", level="INFO", req=["REQ-0001"],
                     detail={"index": i, "sku": sku})
            stock.setdefault(sku, {"free": 0, "reserved": 0, "reserves": []})
            stock[sku]["free"] = free_before + qty
            emit("M-APP", "APP.IN", "c-in", level="INFO", req=["REQ-0001", "REQ-0005"],
                 detail={"index": i, "sku": sku, "qty": qty,
                         "free_before": free_before, "free_after": stock[sku]["free"]})
            done(i, "in")
        elif kind == "out":
            if sku not in stock:
                reject(i, "out", "unknown_sku", sku=sku, qty=qty)
            elif stock[sku]["free"] < qty:
                reject(i, "out", "insufficient_free", sku=sku, qty=qty, free=stock[sku]["free"])
            else:
                free_before = stock[sku]["free"]
                stock[sku]["free"] = free_before - qty
                emit("M-APP", "APP.OUT", "c-out", level="INFO", req=["REQ-0002", "REQ-0005"],
                     detail={"index": i, "sku": sku, "qty": qty, "free_before": free_before,
                             "free_after": stock[sku]["free"],
                             "reserved_after": stock[sku]["reserved"], "reserved_delta": 0})
                done(i, "out")
        elif kind == "reserve":
            rid = op.get("id")
            if sku not in stock:
                reject(i, "reserve", "unknown_sku", id=rid, sku=sku, qty=qty)
            elif rid in _active_ids(stock):
                reject(i, "reserve", "duplicate_id", id=rid, sku=sku, qty=qty)
            elif stock[sku]["free"] < qty:
                reject(i, "reserve", "insufficient_free", id=rid, sku=sku, qty=qty,
                       free=stock[sku]["free"])
            else:
                free_before = stock[sku]["free"]
                stock[sku]["free"] = free_before - qty
                stock[sku]["reserved"] += qty
                stock[sku]["reserves"].append({"id": rid, "qty": qty})
                emit("M-APP", "APP.RESERVE", "c-res", level="INFO", req=["REQ-0003", "REQ-0005"],
                     detail={"index": i, "id": rid, "sku": sku, "qty": qty,
                             "free_before": free_before, "free_after": stock[sku]["free"],
                             "reserved_after": stock[sku]["reserved"]})
                done(i, "reserve")
        elif kind == "cancel":
            rid = op.get("id")
            found = None
            for sku_key, rec in stock.items():
                for r in rec["reserves"]:
                    if r["id"] == rid:
                        found = (sku_key, r)
                        break
                if found:
                    break
            if found is None:
                reject(i, "cancel", "unknown_id", id=rid)
            else:
                sku_key, r = found
                rec = stock[sku_key]
                reserved_before = rec["reserved"]
                rec["reserved"] -= r["qty"]
                free_before = rec["free"]
                rec["free"] = free_before + r["qty"]
                rec["reserves"].remove(r)
                emit("M-APP", "APP.CANCEL", "c-can", level="INFO", req=["REQ-0004", "REQ-0005"],
                     detail={"index": i, "id": rid, "sku": sku_key, "qty": r["qty"],
                             "reserved_before": reserved_before,
                             "reserved_after": rec["reserved"],
                             "free_before": free_before, "free_after": rec["free"]})
                done(i, "cancel")

    result_stock = {sku: {"free": rec["free"], "reserved": rec["reserved"]}
                    for sku, rec in stock.items()}
    emit("M-APP", "APP.RESULT", "c-result", level="INFO", req=["REQ-0005"],
         detail={"failed": list(failed), "stock": result_stock})
    return {"stock": result_stock, "failed": failed}


def _active_ids(stock):
    ids = set()
    for rec in stock.values():
        for r in rec["reserves"]:
            ids.add(r["id"])
    return ids

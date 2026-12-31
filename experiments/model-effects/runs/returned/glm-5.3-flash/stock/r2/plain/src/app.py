# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи stock</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes>APP.ACCEPTED APP.CANCEL APP.FAILED_LIST APP.IN APP.OUT APP.REJECT APP.RESERVE</log-codes>
# </module-contract>
from src.log import emit


def solve(data: dict) -> dict:
    stock = {}
    for sku, qty in data.get("stock", {}).items():
        stock[sku] = {"free": qty, "reserved": 0}

    reservations = {}
    failed = []

    for idx, op in enumerate(data.get("ops", [])):
        kind = op.get("op")
        cid = f"c-{idx}"
        ok = False
        detail = {"op": kind, "index": idx}

        if kind == "in":
            sku, qty = op["sku"], op["qty"]
            before = stock.get(sku)
            before_free = before["free"] if before else 0
            before_exists = sku in stock
            entry = stock.setdefault(sku, {"free": 0, "reserved": 0})
            entry["free"] += qty
            ok = True
            detail.update({
                "sku": sku, "qty": qty,
                "before_exists": before_exists, "after_exists": True,
                "before_free": before_free, "after_free": entry["free"],
                "delta": qty,
            })
            emit("M-APP", "APP.IN", cid, level="INFO", req=["REQ-0001"], detail=detail)

        elif kind == "out":
            sku, qty = op["sku"], op["qty"]
            entry = stock.get(sku)
            if entry is None:
                detail.update({"sku": sku, "qty": qty, "reason": "no_sku",
                               "before_free": 0, "after_free": 0,
                               "free_delta": 0, "reserved_delta": 0})
                emit("M-APP", "APP.REJECT", cid, level="WARN", req=["REQ-0002", "REQ-0005"], detail=detail)
            elif entry["free"] < qty:
                detail.update({"sku": sku, "qty": qty, "reason": "insufficient",
                               "before_free": entry["free"], "after_free": entry["free"],
                               "free_delta": 0, "reserved_delta": 0})
                emit("M-APP", "APP.REJECT", cid, level="WARN", req=["REQ-0002", "REQ-0005"], detail=detail)
            else:
                before_free = entry["free"]
                before_reserved = entry["reserved"]
                entry["free"] -= qty
                ok = True
                detail.update({"sku": sku, "qty": qty,
                               "before_free": before_free, "after_free": entry["free"],
                               "delta": -qty,
                               "before_reserved": before_reserved, "after_reserved": entry["reserved"],
                               "reserved_delta": 0})
                emit("M-APP", "APP.OUT", cid, level="INFO", req=["REQ-0002"], detail=detail)

        elif kind == "reserve":
            rid, sku, qty = op["id"], op["sku"], op["qty"]
            entry = stock.get(sku)
            if rid in reservations:
                detail.update({"id": rid, "sku": sku, "qty": qty, "reason": "duplicate_id",
                               "free_delta": 0, "reserved_delta": 0})
                emit("M-APP", "APP.REJECT", cid, level="WARN", req=["REQ-0003", "REQ-0005"], detail=detail)
            elif entry is None:
                detail.update({"id": rid, "sku": sku, "qty": qty, "reason": "no_sku",
                               "free_delta": 0, "reserved_delta": 0})
                emit("M-APP", "APP.REJECT", cid, level="WARN", req=["REQ-0003", "REQ-0005"], detail=detail)
            elif entry["free"] < qty:
                detail.update({"id": rid, "sku": sku, "qty": qty, "reason": "insufficient",
                               "free_delta": 0, "reserved_delta": 0})
                emit("M-APP", "APP.REJECT", cid, level="WARN", req=["REQ-0003", "REQ-0005"], detail=detail)
            else:
                before_free = entry["free"]
                before_reserved = entry["reserved"]
                entry["free"] -= qty
                entry["reserved"] += qty
                reservations[rid] = {"sku": sku, "qty": qty}
                ok = True
                detail.update({"id": rid, "sku": sku, "qty": qty,
                               "before_free": before_free, "after_free": entry["free"],
                               "free_delta": -qty,
                               "before_reserved": before_reserved, "after_reserved": entry["reserved"],
                               "reserved_delta": qty})
                emit("M-APP", "APP.RESERVE", cid, level="INFO", req=["REQ-0003"], detail=detail)

        elif kind == "cancel":
            rid = op["id"]
            res = reservations.get(rid)
            if res is None:
                detail.update({"id": rid, "reason": "no_reservation",
                               "free_delta": 0, "reserved_delta": 0})
                emit("M-APP", "APP.REJECT", cid, level="WARN", req=["REQ-0004", "REQ-0005"], detail=detail)
            else:
                sku, qty = res["sku"], res["qty"]
                entry = stock[sku]
                before_free = entry["free"]
                before_reserved = entry["reserved"]
                entry["free"] += qty
                entry["reserved"] -= qty
                del reservations[rid]
                ok = True
                detail.update({"id": rid, "sku": sku, "qty": qty,
                               "before_free": before_free, "after_free": entry["free"],
                               "free_delta": qty,
                               "before_reserved": before_reserved, "after_reserved": entry["reserved"],
                               "reserved_delta": -qty})
                emit("M-APP", "APP.CANCEL", cid, level="INFO", req=["REQ-0004"], detail=detail)

        if ok:
            emit("M-APP", "APP.ACCEPTED", cid, level="INFO", req=["REQ-0005"], detail={"index": idx, "op": kind})
        else:
            failed.append(idx)

    emit("M-APP", "APP.FAILED_LIST", "c-final", level="INFO", req=["REQ-0005"], detail={"failed": failed})

    return {"stock": stock, "failed": failed}

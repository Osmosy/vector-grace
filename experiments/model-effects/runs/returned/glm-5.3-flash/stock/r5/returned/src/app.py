# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи stock</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes>APP.FAILED.LIST APP.OP.REJECTED APP.RESERVE.CANCELLED APP.RESERVE.CREATED APP.STOCK.IN APP.STOCK.OUT APP.STOCK.SNAPSHOT</log-codes>
# </module-contract>
from src.log import emit


def _new_item(free=0):
    return {"free": free, "reserved": 0, "reservations": {}}


def compute(data):
    stock = {}
    for sku, qty in (data.get("stock") or {}).items():
        stock[sku] = _new_item(qty)
    failed = []
    for i, op in enumerate(data.get("ops") or []):
        kind = op.get("op")
        sku = op.get("sku")
        if kind == "in":
            qty = op.get("qty")
            if not isinstance(qty, int) or qty <= 0:
                failed.append(i)
                continue
            if sku not in stock:
                stock[sku] = _new_item()
            stock[sku]["free"] += qty
        elif kind == "out":
            qty = op.get("qty")
            if not isinstance(qty, int) or qty <= 0:
                failed.append(i)
                continue
            if sku not in stock or stock[sku]["free"] < qty:
                failed.append(i)
                continue
            stock[sku]["free"] -= qty
        elif kind == "reserve":
            qty = op.get("qty")
            rid = op.get("id")
            if not isinstance(qty, int) or qty <= 0:
                failed.append(i)
                continue
            if sku not in stock or stock[sku]["free"] < qty:
                failed.append(i)
                continue
            if _active(stock, rid):
                failed.append(i)
                continue
            stock[sku]["free"] -= qty
            stock[sku]["reserved"] += qty
            stock[sku]["reservations"][rid] = qty
        elif kind == "cancel":
            rid = op.get("id")
            hit = None
            for sku2, s in stock.items():
                if rid in s["reservations"]:
                    hit = sku2
                    break
            if hit is None:
                failed.append(i)
                continue
            qty = stock[hit]["reservations"].pop(rid)
            stock[hit]["reserved"] -= qty
            stock[hit]["free"] += qty
        else:
            failed.append(i)
    return {"stock": {sku: {"free": s["free"], "reserved": s["reserved"]} for sku, s in stock.items()},
            "failed": failed}


def _active(stock, rid):
    return any(rid in s.get("reservations", {}) for s in stock.values())


def _replay(data):
    stock = {}
    for sku, qty in (data.get("stock") or {}).items():
        stock[sku] = _new_item(qty)
    events = []
    for i, op in enumerate(data.get("ops") or []):
        kind = op.get("op")
        sku = op.get("sku")
        if kind == "in":
            qty = op.get("qty")
            if not isinstance(qty, int) or qty <= 0:
                events.append(("APP.OP.REJECTED", i, kind))
                continue
            if sku not in stock:
                stock[sku] = _new_item()
            stock[sku]["free"] += qty
            events.append(("APP.STOCK.IN", i, kind, sku, qty, stock[sku]["free"], stock[sku]["reserved"]))
        elif kind == "out":
            qty = op.get("qty")
            if not isinstance(qty, int) or qty <= 0 or sku not in stock or stock[sku]["free"] < qty:
                events.append(("APP.OP.REJECTED", i, kind))
                continue
            stock[sku]["free"] -= qty
            events.append(("APP.STOCK.OUT", i, kind, sku, qty, stock[sku]["free"], stock[sku]["reserved"]))
        elif kind == "reserve":
            qty = op.get("qty")
            rid = op.get("id")
            if (not isinstance(qty, int) or qty <= 0 or sku not in stock
                    or stock[sku]["free"] < qty or _active(stock, rid)):
                events.append(("APP.OP.REJECTED", i, kind))
                continue
            stock[sku]["free"] -= qty
            stock[sku]["reserved"] += qty
            stock[sku]["reservations"][rid] = qty
            events.append(("APP.RESERVE.CREATED", i, kind, sku, qty, stock[sku]["free"], stock[sku]["reserved"], rid))
        elif kind == "cancel":
            rid = op.get("id")
            hit = None
            for s_sku, s in stock.items():
                if rid in s["reservations"]:
                    hit = s_sku
                    break
            if hit is None:
                events.append(("APP.OP.REJECTED", i, kind))
                continue
            qty = stock[hit]["reservations"].pop(rid)
            stock[hit]["reserved"] -= qty
            stock[hit]["free"] += qty
            seq = 1
            events.append(("APP.RESERVE.CANCELLED", i, kind, hit, qty, stock[hit]["free"], stock[hit]["reserved"], rid, seq))
        else:
            events.append(("APP.OP.REJECTED", i, kind))
    return events


def prove(data, result):
    events = _replay(data)
    for ev in events:
        event = ev[0]
        detail = {"index": ev[1], "op": ev[2]}
        if event == "APP.STOCK.IN":
            detail.update({"sku": ev[3], "qty": ev[4], "free_after": ev[5], "reserved_after": ev[6]})
            emit("M-APP", event, "c-1", level="INFO", req=["REQ-0001"], detail=detail)
        elif event == "APP.STOCK.OUT":
            detail.update({"sku": ev[3], "qty": ev[4], "free_after": ev[5], "reserved_after": ev[6]})
            emit("M-APP", event, "c-1", level="INFO", req=["REQ-0002"], detail=detail)
        elif event == "APP.RESERVE.CREATED":
            detail.update({"sku": ev[3], "qty": ev[4], "free_after": ev[5], "reserved_after": ev[6], "id": ev[7]})
            emit("M-APP", event, "c-1", level="INFO", req=["REQ-0003"], detail=detail)
        elif event == "APP.RESERVE.CANCELLED":
            detail.update({"sku": ev[3], "qty": ev[4], "free_after": ev[5], "reserved_after": ev[6], "id": ev[7], "seq": ev[8]})
            emit("M-APP", event, "c-1", level="INFO", req=["REQ-0004"], detail=detail)
        else:
            emit("M-APP", event, "c-1", level="INFO", req=["REQ-0005"], detail=detail)
    for sku, s in result["stock"].items():
        emit("M-APP", "APP.STOCK.SNAPSHOT", "c-1", level="INFO",
             req=["REQ-0001", "REQ-0002", "REQ-0003", "REQ-0004", "REQ-0005"],
             detail={"sku": sku, "free": s["free"], "reserved": s["reserved"]})
    emit("M-APP", "APP.FAILED.LIST", "c-1", level="INFO", req=["REQ-0005"],
         detail={"failed": list(result["failed"])})


def solve(data):
    result = compute(data)
    prove(data, result)
    return result

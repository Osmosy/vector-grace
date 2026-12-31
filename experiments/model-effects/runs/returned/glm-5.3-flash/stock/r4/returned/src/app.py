# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи stock</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes>OP.REJECT STOCK.CANCEL STOCK.IN STOCK.NEW STOCK.OUT STOCK.RESERVE</log-codes>
# </module-contract>
from src.log import emit


def compute(data):
    stock = {}
    for sku, qty in data.get("stock", {}).items():
        stock[sku] = {"free": qty, "reserved": 0}
    failed = []
    active = {}
    for idx, op in enumerate(data.get("ops", [])):
        kind = op.get("op")
        if kind == "in":
            sku, qty = op["sku"], op["qty"]
            if sku not in stock:
                stock[sku] = {"free": 0, "reserved": 0}
            stock[sku]["free"] += qty
        elif kind == "out":
            sku, qty = op["sku"], op["qty"]
            if sku not in stock or stock[sku]["free"] < qty:
                failed.append(idx)
            else:
                stock[sku]["free"] -= qty
        elif kind == "reserve":
            rid, sku, qty = op["id"], op["sku"], op["qty"]
            if rid in active or sku not in stock or stock[sku]["free"] < qty:
                failed.append(idx)
            else:
                stock[sku]["free"] -= qty
                stock[sku]["reserved"] += qty
                active[rid] = (sku, qty)
        elif kind == "cancel":
            rid = op["id"]
            if rid not in active:
                failed.append(idx)
            else:
                sku, qty = active.pop(rid)
                stock[sku]["free"] += qty
                stock[sku]["reserved"] -= qty
    return {"stock": stock, "failed": failed}


def prove(data, result):
    stock = {}
    for sku, qty in data.get("stock", {}).items():
        stock[sku] = {"free": qty, "reserved": 0}
    active = {}
    failed = result["failed"]
    fi = 0
    for idx, op in enumerate(data.get("ops", [])):
        kind = op.get("op")
        if fi < len(failed) and failed[fi] == idx:
            fi += 1
            emit("M-APP", "OP.REJECT", "c-9", level="INFO",
                 req=["REQ-0005"], detail={"idx": idx, "op": kind})
            continue
        if kind == "in":
            sku, qty = op["sku"], op["qty"]
            fresh = sku not in stock
            if fresh:
                stock[sku] = {"free": 0, "reserved": 0}
            stock[sku]["free"] += qty
            if fresh:
                emit("M-APP", "STOCK.NEW", "c-2", level="INFO",
                     req=["REQ-0001"],
                     detail={"sku": sku, "qty": qty, "free_after": stock[sku]["free"]})
            else:
                emit("M-APP", "STOCK.IN", "c-1", level="INFO",
                     req=["REQ-0001"],
                     detail={"sku": sku, "qty": qty, "free_after": stock[sku]["free"]})
        elif kind == "out":
            sku, qty = op["sku"], op["qty"]
            stock[sku]["free"] -= qty
            emit("M-APP", "STOCK.OUT", "c-3", level="INFO",
                 req=["REQ-0002"],
                 detail={"sku": sku, "qty": qty, "free_after": stock[sku]["free"]})
        elif kind == "reserve":
            rid, sku, qty = op["id"], op["sku"], op["qty"]
            stock[sku]["free"] -= qty
            stock[sku]["reserved"] += qty
            active[rid] = (sku, qty)
            emit("M-APP", "STOCK.RESERVE", "c-5", level="INFO",
                 req=["REQ-0003"],
                 detail={"id": rid, "sku": sku, "qty": qty,
                         "free_after": stock[sku]["free"],
                         "reserved_after": stock[sku]["reserved"]})
        elif kind == "cancel":
            rid = op["id"]
            sku, qty = active.pop(rid)
            stock[sku]["free"] += qty
            stock[sku]["reserved"] -= qty
            emit("M-APP", "STOCK.CANCEL", "c-7", level="INFO",
                 req=["REQ-0004"],
                 detail={"id": rid, "sku": sku, "qty": qty,
                         "free_after": stock[sku]["free"],
                         "reserved_after": stock[sku]["reserved"]})


def solve(data):
    result = compute(data)
    prove(data, result)
    return result

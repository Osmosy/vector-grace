# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи stock</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes>APP.CANCEL APP.FAILED APP.IN APP.OK APP.OUT APP.REJECT APP.RESERVE</log-codes>
# </module-contract>
from src.log import emit


def solve(data: dict) -> dict:
    stock = {}
    for sku, qty in data.get("stock", {}).items():
        stock[sku] = {"free": qty, "reserved": 0}

    reserves = {}
    failed = []

    ops = data.get("ops", [])
    for i, op in enumerate(ops):
        kind = op.get("op")
        sku = op.get("sku")
        qty = op.get("qty")

        if kind == "in":
            if sku not in stock:
                stock[sku] = {"free": 0, "reserved": 0}
                created = True
            else:
                created = False
            stock[sku]["free"] += qty
            emit("M-APP", "APP.IN", "c-1", level="INFO", req=["REQ-0001"],
                 detail={"op_index": i, "sku": sku, "qty": qty,
                         "free_delta": qty, "created": created})
            emit("M-APP", "APP.OK", "c-9", level="INFO", req=["REQ-0005"],
                 detail={"op_index": i})
            continue

        if kind == "out":
            if sku not in stock or stock[sku]["free"] < qty:
                reason = "no_sku" if sku not in stock else "not_enough_free"
                emit("M-APP", "APP.REJECT", "c-4", level="WARN", req=["REQ-0002"],
                     detail={"op_index": i, "op": "out", "reason": reason})
                failed.append(i)
                emit("M-APP", "APP.FAILED", "c-9", level="INFO", req=["REQ-0005"],
                     detail={"op_index": i})
            else:
                stock[sku]["free"] -= qty
                emit("M-APP", "APP.OUT", "c-3", level="INFO", req=["REQ-0002"],
                     detail={"op_index": i, "sku": sku, "qty": qty,
                             "free_delta": -qty})
                emit("M-APP", "APP.OK", "c-9", level="INFO", req=["REQ-0005"],
                     detail={"op_index": i})
            continue

        if kind == "reserve":
            if sku not in stock:
                reason = "no_sku"
            elif stock[sku]["free"] < qty:
                reason = "not_enough_free"
            elif op.get("id") in reserves:
                reason = "duplicate_id"
            else:
                reason = None
            if reason is not None:
                emit("M-APP", "APP.REJECT", "c-6", level="WARN", req=["REQ-0003"],
                     detail={"op_index": i, "op": "reserve", "reason": reason})
                failed.append(i)
                emit("M-APP", "APP.FAILED", "c-9", level="INFO", req=["REQ-0005"],
                     detail={"op_index": i})
            else:
                stock[sku]["free"] -= qty
                stock[sku]["reserved"] += qty
                reserves[op["id"]] = {"sku": sku, "qty": qty}
                emit("M-APP", "APP.RESERVE", "c-5", level="INFO", req=["REQ-0003"],
                     detail={"op_index": i, "id": op["id"], "sku": sku, "qty": qty,
                             "free_delta": -qty, "reserved_delta": qty})
                emit("M-APP", "APP.OK", "c-9", level="INFO", req=["REQ-0005"],
                     detail={"op_index": i})
            continue

        if kind == "cancel":
            rid = op.get("id")
            if rid not in reserves:
                emit("M-APP", "APP.REJECT", "c-8", level="WARN", req=["REQ-0004"],
                     detail={"op_index": i, "op": "cancel", "reason": "unknown_id"})
                failed.append(i)
                emit("M-APP", "APP.FAILED", "c-9", level="INFO", req=["REQ-0005"],
                     detail={"op_index": i})
            else:
                r = reserves.pop(rid)
                stock[r["sku"]]["free"] += r["qty"]
                stock[r["sku"]]["reserved"] -= r["qty"]
                emit("M-APP", "APP.CANCEL", "c-7", level="INFO", req=["REQ-0004"],
                     detail={"op_index": i, "id": rid, "sku": r["sku"], "qty": r["qty"],
                             "free_delta": r["qty"], "reserved_delta": -r["qty"]})
                emit("M-APP", "APP.OK", "c-9", level="INFO", req=["REQ-0005"],
                     detail={"op_index": i})
            continue

        emit("M-APP", "APP.REJECT", "c-9", level="WARN", req=["REQ-0005"],
             detail={"op_index": i, "op": kind, "reason": "unknown_op"})
        failed.append(i)
        emit("M-APP", "APP.FAILED", "c-9", level="INFO", req=["REQ-0005"],
             detail={"op_index": i})

    return {"stock": stock, "failed": failed}

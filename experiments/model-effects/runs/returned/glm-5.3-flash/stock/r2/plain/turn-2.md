<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 2516, "completion_tokens": 2746, "total_tokens": 5262, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 920}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0017504, "allowance": 0.0017504, "tokens": {"input": 2516, "output": 2746, "reasoning": 920, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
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
>>>

<<<FILE scenario.json
[
  {
    "stock": {"nut": 5},
    "ops": [
      {"op": "in", "sku": "nut", "qty": 2},
      {"op": "out", "sku": "nut", "qty": 1},
      {"op": "reserve", "id": "r1", "sku": "nut", "qty": 3},
      {"op": "cancel", "id": "r1"}
    ]
  },
  {
    "stock": {},
    "ops": [
      {"op": "in", "sku": "bolt", "qty": 3},
      {"op": "out", "sku": "bolt", "qty": 3},
      {"op": "out", "sku": "bolt", "qty": 1},
      {"op": "out", "sku": "screw", "qty": 1},
      {"op": "reserve", "id": "r1", "sku": "bolt", "qty": 1},
      {"op": "reserve", "id": "r2", "sku": "screw", "qty": 1},
      {"op": "cancel", "id": "r1"}
    ]
  },
  {
    "stock": {"nut": 5},
    "ops": [
      {"op": "reserve", "id": "r1", "sku": "nut", "qty": 3},
      {"op": "reserve", "id": "r1", "sku": "nut", "qty": 1},
      {"op": "reserve", "id": "r2", "sku": "nut", "qty": 5},
      {"op": "cancel", "id": "r1"},
      {"op": "cancel", "id": "r1"},
      {"op": "out", "sku": "nut", "qty": 5},
      {"op": "out", "sku": "nut", "qty": 1}
    ]
  }
]
>>>

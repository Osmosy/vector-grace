<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 2773, "completion_tokens": 4343, "total_tokens": 7116, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 2377}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00258745, "allowance": 0.00258745, "tokens": {"input": 2773, "output": 4343, "reasoning": 2377, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from src.log import emit


def solve(data: dict) -> dict:
    stock = {}
    for sku, qty in data.get("stock", {}).items():
        stock[sku] = {"free": qty, "reserved": 0}
    failed = []

    def reject(index, op, reason, **extra):
        detail = {"index": index, "op": op, "reason": reason}
        detail.update(extra)
        emit("M-APP", "APP.REJECT", "c-reject", level="INFO", req=["REQ-0002", "REQ-0003", "REQ-0004", "REQ-0005"], detail=detail)
        failed.append(index)

    for i, op in enumerate(data.get("ops", [])):
        kind = op.get("op")
        sku = op.get("sku")
        qty = op.get("qty")
        if kind == "in":
            if sku in stock:
                free_before = stock[sku]["free"]
            else:
                free_before = 0
                emit("M-APP", "APP.STOCK_ADDED", "c-add", level="INFO", req=["REQ-0001"], detail={"index": i, "sku": sku})
            stock.setdefault(sku, {"free": 0, "reserved": 0})
            stock[sku]["free"] = free_before + qty
            emit("M-APP", "APP.IN", "c-in", level="INFO", req=["REQ-0001", "REQ-0005"],
                 detail={"index": i, "sku": sku, "qty": qty, "free_before": free_before, "free_after": stock[sku]["free"]})
            emit("M-APP", "APP.OP_DONE", "c-done", level="INFO", req=["REQ-0005"], detail={"index": i, "op": "in"})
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
                             "free_after": stock[sku]["free"], "reserved_after": stock[sku]["reserved"],
                             "reserved_delta": 0})
                emit("M-APP", "APP.OP_DONE", "c-done", level="INFO", req=["REQ-0005"], detail={"index": i, "op": "out"})
        elif kind == "reserve":
            rid = op.get("id")
            if sku not in stock:
                reject(i, "reserve", "unknown_sku", id=rid, sku=sku, qty=qty)
            elif any(r["id"] == rid for r in stock[sku].get("reserves", [])) or rid in _active_ids(stock):
                reject(i, "reserve", "duplicate_id", id=rid, sku=sku, qty=qty)
            elif stock[sku]["free"] < qty:
                reject(i, "reserve", "insufficient_free", id=rid, sku=sku, qty=qty, free=stock[sku]["free"])
            else:
                free_before = stock[sku]["free"]
                stock[sku]["free"] = free_before - qty
                stock[sku]["reserved"] += qty
                stock[sku].setdefault("reserves", []).append({"id": rid, "qty": qty})
                emit("M-APP", "APP.RESERVE", "c-res", level="INFO", req=["REQ-0003", "REQ-0005"],
                     detail={"index": i, "id": rid, "sku": sku, "qty": qty, "free_before": free_before,
                             "free_after": stock[sku]["free"], "reserved_after": stock[sku]["reserved"]})
                emit("M-APP", "APP.OP_DONE", "c-done", level="INFO", req=["REQ-0005"], detail={"index": i, "op": "reserve"})
        elif kind == "cancel":
            rid = op.get("id")
            found = None
            for sku_key, rec in stock.items():
                for r in rec.get("reserves", []):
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
                             "reserved_before": reserved_before, "reserved_after": rec["reserved"],
                             "free_before": free_before, "free_after": rec["free"]})
                emit("M-APP", "APP.OP_DONE", "c-done", level="INFO", req=["REQ-0005"], detail={"index": i, "op": "cancel"})

    emit("M-APP", "APP.RESULT", "c-result", level="INFO", req=["REQ-0005"],
         detail={"failed": list(failed), "stock": {sku: {"free": rec["free"], "reserved": rec["reserved"]} for sku, rec in stock.items()}})
    return {"stock": {sku: {"free": rec["free"], "reserved": rec["reserved"]} for sku, rec in stock.items()},
            "failed": failed}


def _active_ids(stock):
    ids = set()
    for rec in stock.values():
        for r in rec.get("reserves", []):
            ids.add(r["id"])
    return ids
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
    "stock": {"nut": 4},
    "ops": [
      {"op": "in", "sku": "nut", "qty": 2},
      {"op": "out", "sku": "nut", "qty": 1},
      {"op": "in", "sku": "nut", "qty": 1},
      {"op": "reserve", "id": "r1", "sku": "nut", "qty": 7},
      {"op": "reserve", "id": "r1", "sku": "nut", "qty": 6},
      {"op": "reserve", "id": "r1", "sku": "nut", "qty": 1},
      {"op": "cancel", "id": "zz"},
      {"op": "cancel", "id": "r1"}
    ]
  },
  {
    "stock": {},
    "ops": [
      {"op": "in", "sku": "nut", "qty": 1},
      {"op": "in", "sku": "newsku", "qty": 3},
      {"op": "in", "sku": "nut", "qty": 5},
      {"op": "out", "sku": "ghost", "qty": 1},
      {"op": "in", "sku": "nut", "qty": 2},
      {"op": "out", "sku": "nut", "qty": 9},
      {"op": "reserve", "id": "r9", "sku": "ghost", "qty": 1}
    ]
  },
  {
    "stock": {},
    "ops": [
      {"op": "in", "sku": "x", "qty": 1},
      {"op": "out", "sku": "x", "qty": 1}
    ]
  },
  {
    "stock": {"nut": 5},
    "ops": [
      {"op": "reserve", "id": "r1", "sku": "nut", "qty": 2},
      {"op": "reserve", "id": "r1", "sku": "nut", "qty": 2},
      {"op": "cancel", "id": "r1"}
    ]
  }
]
>>>

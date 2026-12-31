<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 3881, "completion_tokens": 1494, "total_tokens": 5375, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 70}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00132915, "allowance": 0.00132915, "tokens": {"input": 3881, "output": 1494, "reasoning": 70, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from src.log import emit


def solve(data: dict) -> dict:
    stock = {}
    for sku, qty in data.get("stock", {}).items():
        stock[sku] = {"free": qty, "reserved": 0}

    active = {}
    failed = []

    ops = data.get("ops", [])
    for i, op in enumerate(ops):
        kind = op.get("op")
        if kind == "in":
            sku, qty = op["sku"], op["qty"]
            s = stock.setdefault(sku, {"free": 0, "reserved": 0})
            before = s["free"]
            s["free"] += qty
            emit("M-APP", "APP.IN", "c-1", level="INFO", req=["REQ-0001"],
                 detail={"sku": sku, "qty": qty, "free_before": before,
                         "free_after": s["free"], "reserved_after": s["reserved"]})
        elif kind == "out":
            sku, qty = op["sku"], op["qty"]
            s = stock.get(sku)
            if s is not None and s["free"] >= qty:
                before = s["free"]
                s["free"] -= qty
                emit("M-APP", "APP.OUT", "c-1", level="INFO", req=["REQ-0002"],
                     detail={"sku": sku, "qty": qty, "free_before": before,
                             "free_after": s["free"], "reserved_after": s["reserved"]})
            else:
                failed.append(i)
                emit("M-APP", "APP.REJECT", "c-1", level="INFO", req=["REQ-0002", "REQ-0005"],
                     detail={"op": "out", "sku": sku, "qty": qty, "index": i})
        elif kind == "reserve":
            rid, sku, qty = op["id"], op["sku"], op["qty"]
            s = stock.get(sku)
            if s is not None and s["free"] >= qty and rid not in active:
                fb, rb = s["free"], s["reserved"]
                s["free"] -= qty
                s["reserved"] += qty
                active[rid] = {"sku": sku, "qty": qty}
                emit("M-APP", "APP.RESERVE", "c-1", level="INFO", req=["REQ-0003"],
                     detail={"id": rid, "sku": sku, "qty": qty, "free_before": fb,
                             "free_after": s["free"], "reserved_before": rb,
                             "reserved_after": s["reserved"]})
            else:
                failed.append(i)
                emit("M-APP", "APP.REJECT", "c-1", level="INFO", req=["REQ-0003", "REQ-0005"],
                     detail={"op": "reserve", "id": rid, "sku": sku, "qty": qty, "index": i})
        elif kind == "cancel":
            rid = op["id"]
            r = active.get(rid)
            if r is not None:
                s = stock[r["sku"]]
                fb, rb = s["free"], s["reserved"]
                s["free"] += r["qty"]
                s["reserved"] -= r["qty"]
                del active[rid]
                emit("M-APP", "APP.CANCEL", "c-1", level="INFO", req=["REQ-0004"],
                     detail={"id": rid, "sku": r["sku"], "qty": r["qty"], "free_before": fb,
                             "free_after": s["free"], "reserved_before": rb,
                             "reserved_after": s["reserved"]})
            else:
                failed.append(i)
                emit("M-APP", "APP.REJECT", "c-1", level="INFO", req=["REQ-0004", "REQ-0005"],
                     detail={"op": "cancel", "id": rid, "index": i})

    emit("M-APP", "APP.RESULT", "c-1", level="INFO", req=["REQ-0005"],
         detail={"failed": failed,
                 "stock": {k: {"free": v["free"], "reserved": v["reserved"]} for k, v in stock.items()}})

    return {"stock": {k: {"free": v["free"], "reserved": v["reserved"]} for k, v in stock.items()},
            "failed": failed}
>>>

<<<FILE scenario.json
[
  {"stock": {"nut": 5}, "ops": [
    {"op": "in", "sku": "nut", "qty": 2},
    {"op": "out", "sku": "nut", "qty": 1},
    {"op": "reserve", "id": "r1", "sku": "nut", "qty": 3},
    {"op": "cancel", "id": "r1"}
  ]},
  {"stock": {}, "ops": [
    {"op": "in", "sku": "bolt", "qty": 4},
    {"op": "in", "sku": "bolt", "qty": 1},
    {"op": "out", "sku": "bolt", "qty": 5},
    {"op": "out", "sku": "bolt", "qty": 1},
    {"op": "out", "sku": "ghost", "qty": 1},
    {"op": "in", "sku": "bolt", "qty": 3}
  ]},
  {"stock": {"nut": 5}, "ops": [
    {"op": "reserve", "id": "r1", "sku": "nut", "qty": 3},
    {"op": "reserve", "id": "r1", "sku": "nut", "qty": 1},
    {"op": "reserve", "id": "r2", "sku": "nut", "qty": 3},
    {"op": "reserve", "id": "r3", "sku": "ghost", "qty": 1},
    {"op": "cancel", "id": "r1"},
    {"op": "cancel", "id": "r1"},
    {"op": "cancel", "id": "rX"}
  ]},
  {"stock": {"nut": 5}, "ops": [
    {"op": "out", "sku": "nut", "qty": 5},
    {"op": "out", "sku": "nut", "qty": 1},
    {"op": "in", "sku": "nut", "qty": 2}
  ]}
]
>>>

<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 2542, "completion_tokens": 3177, "total_tokens": 5719, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 1361}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0019698, "allowance": 0.0019698, "tokens": {"input": 2542, "output": 3177, "reasoning": 1361, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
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
    failed = set(result["failed"])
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
                             "reserved_before": rb, "reserved_after": s["reserved"]})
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
                             "reserved_before": rb, "reserved_after": s["reserved"]})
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
                             "reserved_before": rb, "reserved_after": s["reserved"]})


def solve(data):
    result = compute(data)
    prove(data, result)
    return result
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
      {"op": "in", "sku": "bolt", "qty": 3}
    ]
  },
  {
    "stock": {"a": 2},
    "ops": [
      {"op": "out", "sku": "a", "qty": 2},
      {"op": "out", "sku": "a", "qty": 1},
      {"op": "out", "sku": "zz", "qty": 1},
      {"op": "reserve", "id": "r1", "sku": "a", "qty": 1},
      {"op": "cancel", "id": "x1"}
    ]
  },
  {
    "stock": {"b": 5},
    "ops": [
      {"op": "reserve", "id": "r1", "sku": "b", "qty": 3},
      {"op": "reserve", "id": "r1", "sku": "b", "qty": 1},
      {"op": "out", "sku": "b", "qty": 3},
      {"op": "cancel", "id": "r1"},
      {"op": "in", "sku": "b", "qty": 1},
      {"op": "out", "sku": "b", "qty": 4}
    ]
  }
]
>>>

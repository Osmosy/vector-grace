<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 2955, "completion_tokens": 3251, "total_tokens": 6206, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 1301}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00206875, "allowance": 0.00206875, "tokens": {"input": 2955, "output": 3251, "reasoning": 1301, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from src.log import emit


def compute(data):
    stock = {}
    for sku, qty in (data.get("stock") or {}).items():
        stock[sku] = {"free": qty, "reserved": 0}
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
                stock[sku] = {"free": 0, "reserved": 0}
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
            for sku, s in stock.items():
                if rid in s["reservations"]:
                    hit = sku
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
    return any(rid in s["reservations"] for s in stock.values())


def _replay(data):
    stock = {}
    for sku, qty in (data.get("stock") or {}).items():
        stock[sku] = {"free": qty, "reserved": 0, "reservations": {}}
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
                stock[sku] = {"free": 0, "reserved": 0, "reservations": {}}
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
                    or stock[sku]["free"] < qty or any(rid in s["reservations"] for s in stock.values())):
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
      {"op": "in", "sku": "box", "qty": 3},
      {"op": "out", "sku": "box", "qty": 3},
      {"op": "in", "sku": "box", "qty": 2},
      {"op": "reserve", "id": "a", "sku": "box", "qty": 2},
      {"op": "cancel", "id": "a"}
    ]
  },
  {
    "stock": {"x": 2},
    "ops": [
      {"op": "reserve", "id": "z", "sku": "x", "qty": 2},
      {"op": "cancel", "id": "z"}
    ]
  }
]
>>>

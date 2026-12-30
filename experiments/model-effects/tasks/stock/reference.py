def solve(data: dict) -> dict:
    free = dict(data["stock"])
    held, active, failed = {}, {}, []
    for n, o in enumerate(data["ops"]):
        op = o["op"]
        if op == "in":
            free[o["sku"]] = free.get(o["sku"], 0) + o["qty"]
        elif op == "cancel" and o["id"] in active:
            sku, qty = active.pop(o["id"])
            held[sku] -= qty
            free[sku] += qty
        elif op in ("out", "reserve") and free.get(o["sku"], 0) >= o["qty"] and not (op == "reserve" and o["id"] in active):
            free[o["sku"]] -= o["qty"]
            if op == "reserve":
                active[o["id"]] = (o["sku"], o["qty"])
                held[o["sku"]] = held.get(o["sku"], 0) + o["qty"]
        else:
            failed.append(n)
    return {"stock": {s: {"free": q, "reserved": held.get(s, 0)} for s, q in free.items()}, "failed": failed}

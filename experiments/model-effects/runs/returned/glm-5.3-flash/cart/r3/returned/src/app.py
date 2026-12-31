# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи cart</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes>APP.COUPON APP.DISCOUNT APP.ITEM APP.SHIPPING APP.SUBTOTAL APP.TOTAL</log-codes>
# </module-contract>
def compute(data):
    items = data.get("items") or []
    coupon = data.get("coupon")
    member = bool(data.get("member"))

    subtotal = 0
    for it in items:
        subtotal += it["price"] * it["qty"]

    discount = 0
    if coupon == "SALE10":
        discount = subtotal * 10 // 100
    elif member:
        discount = subtotal * 5 // 100

    after = subtotal - discount
    if subtotal == 0:
        shipping = 0
    elif after >= 3000:
        shipping = 0
    else:
        shipping = 300

    return {
        "subtotal": subtotal,
        "discount": discount,
        "shipping": shipping,
        "total": subtotal - discount + shipping,
    }


def prove(data, result):
    from src.log import emit

    items = data.get("items") or []
    coupon = data.get("coupon")
    member = bool(data.get("member"))

    subtotal = result["subtotal"]
    discount = result["discount"]
    shipping = result["shipping"]
    total = result["total"]

    for it in items:
        emit("M-APP", "APP.ITEM", "c-1", level="INFO", req=["REQ-0001"],
             detail={"sku": it["sku"], "line": it["price"] * it["qty"]})
    emit("M-APP", "APP.SUBTOTAL", "c-1", level="INFO", req=["REQ-0001"],
         detail={"value": subtotal})

    if coupon == "SALE10":
        emit("M-APP", "APP.COUPON", "c-1", level="INFO", req=["REQ-0002"],
             detail={"code": coupon, "discount": discount})
        emit("M-APP", "APP.DISCOUNT", "c-1", level="INFO", req=["REQ-0002", "REQ-0003"],
             detail={"source": "coupon", "discount": discount, "with_coupon": True})
    elif coupon is not None:
        emit("M-APP", "APP.COUPON", "c-1", level="INFO", req=["REQ-0002"],
             detail={"code": coupon, "discount": 0})

    if member and coupon != "SALE10":
        emit("M-APP", "APP.DISCOUNT", "c-1", level="INFO", req=["REQ-0003"],
             detail={"source": "member", "discount": discount, "with_coupon": False})

    if subtotal == 0:
        reason = "empty"
    elif subtotal - discount >= 3000:
        reason = "threshold"
    else:
        reason = "standard"
    emit("M-APP", "APP.SHIPPING", "c-1", level="INFO", req=["REQ-0004"],
         detail={"amount": shipping, "reason": reason})

    assert total == subtotal - discount + shipping
    emit("M-APP", "APP.TOTAL", "c-1", level="INFO", req=["REQ-0005"],
         detail={"subtotal": subtotal, "discount": discount,
                 "shipping": shipping, "total": total})


def solve(data):
    result = compute(data)
    prove(data, result)
    return result

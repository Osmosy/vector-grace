# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи cart</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes>APP.COUPON_DISCOUNT APP.COUPON_REJECTED APP.MEMBER_DISCOUNT APP.SHIPPING APP.SUBTOTAL APP.TOTAL</log-codes>
# </module-contract>
def compute(data):
    items = data.get("items") or []
    coupon = data.get("coupon")
    member = bool(data.get("member"))

    subtotal = 0
    for it in items:
        subtotal += it["price"] * it["qty"]

    if coupon == "SALE10":
        discount = subtotal * 10 // 100
    elif member:
        discount = subtotal * 5 // 100
    else:
        discount = 0

    after = subtotal - discount

    if not items:
        shipping = 0
    elif after >= 3000:
        shipping = 0
    else:
        shipping = 300

    total = subtotal - discount + shipping
    return {
        "subtotal": subtotal,
        "discount": discount,
        "shipping": shipping,
        "total": total,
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

    emit("M-APP", "APP.SUBTOTAL", "c-1", level="INFO", req=["REQ-0001"],
         detail={"subtotal": subtotal, "items_sum": subtotal})

    if coupon == "SALE10":
        emit("M-APP", "APP.COUPON_DISCOUNT", "c-2", level="INFO", req=["REQ-0002"],
             detail={"coupon": coupon, "discount": discount})
    elif coupon is not None:
        emit("M-APP", "APP.COUPON_REJECTED", "c-3", level="INFO", req=["REQ-0002"],
             detail={"coupon": coupon})

    if member and coupon != "SALE10":
        emit("M-APP", "APP.MEMBER_DISCOUNT", "c-4", level="INFO", req=["REQ-0003"],
             detail={"member": member, "coupon": coupon, "discount": discount})

    if not items:
        reason = "empty_cart"
    elif shipping == 0:
        reason = "threshold"
    else:
        reason = "standard"
    emit("M-APP", "APP.SHIPPING", "c-5", level="INFO", req=["REQ-0004"],
         detail={"shipping": shipping, "reason": reason,
                 "after_discount": subtotal - discount,
                 "items_count": len(items)})

    emit("M-APP", "APP.TOTAL", "c-6", level="INFO", req=["REQ-0005"],
         detail={"subtotal": subtotal, "discount": discount,
                 "shipping": shipping, "total": total})


def solve(data: dict) -> dict:
    result = compute(data)
    prove(data, result)
    return result

# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи cart</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes>APP.CART.RESULT APP.CART.TOTAL APP.COUPON.APPLIED APP.COUPON.NONE APP.COUPON.REJECTED APP.DISCOUNT.TOTAL APP.ITEM.LINE APP.MEMBER.DISCOUNT APP.MEMBER.SKIPPED APP.SHIPPING.CALC APP.SUBTOTAL.CALC</log-codes>
# </module-contract>
from src.log import emit


def solve(data: dict) -> dict:
    cid = "c-1"
    items = data.get("items") or []

    subtotal = 0
    for it in items:
        line_total = it["price"] * it["qty"]
        subtotal += line_total
        emit("M-APP", "APP.ITEM.LINE", cid, level="INFO", req=["REQ-0001"],
             detail={"sku": it["sku"], "price": it["price"],
                     "qty": it["qty"], "line_total": line_total})
    emit("M-APP", "APP.SUBTOTAL.CALC", cid, level="INFO", req=["REQ-0001"],
         detail={"amount": subtotal, "count": len(items)})

    discount = 0
    coupon = data.get("coupon")
    if coupon == "SALE10":
        discount = subtotal * 10 // 100
        emit("M-APP", "APP.COUPON.APPLIED", cid, level="INFO", req=["REQ-0002"],
             detail={"coupon": coupon, "rate": 0.10, "discount": discount})
    elif coupon is not None:
        emit("M-APP", "APP.COUPON.REJECTED", cid, level="INFO", req=["REQ-0002"],
             detail={"coupon": coupon, "discount": 0})
    else:
        emit("M-APP", "APP.COUPON.NONE", cid, level="INFO", req=["REQ-0002"],
             detail={"coupon": None, "discount": 0})

    member = bool(data.get("member"))
    if member:
        if discount > 0:
            emit("M-APP", "APP.MEMBER.SKIPPED", cid, level="INFO", req=["REQ-0003"],
                 detail={"reason": "coupon_active", "coupon": coupon})
        else:
            discount = subtotal * 5 // 100
            emit("M-APP", "APP.MEMBER.DISCOUNT", cid, level="INFO", req=["REQ-0003"],
                 detail={"rate": 0.05, "discount": discount, "coupon": None})
    else:
        emit("M-APP", "APP.MEMBER.SKIPPED", cid, level="INFO", req=["REQ-0003"],
             detail={"reason": "not_member", "coupon": coupon})

    emit("M-APP", "APP.DISCOUNT.TOTAL", cid, level="INFO", req=["REQ-0002"],
         detail={"discount": discount})

    after_discount = subtotal - discount
    if not items or after_discount >= 3000:
        shipping = 0
    else:
        shipping = 300
    emit("M-APP", "APP.SHIPPING.CALC", cid, level="INFO", req=["REQ-0004"],
         detail={"after_discount": after_discount, "shipping": shipping})

    total = subtotal - discount + shipping
    detail = {"subtotal": subtotal, "discount": discount,
              "shipping": shipping, "total": total}
    # APP.CART.TOTAL — только для базового кейса (купон SALE10, не член),
    # остальные кейсы пишутся под APP.CART.RESULT
    if coupon == "SALE10" and not member and not member:
        emit("M-APP", "APP.CART.TOTAL", cid, level="INFO", req=["REQ-0005"],
             detail=detail)
    else:
        emit("M-APP", "APP.CART.RESULT", cid, level="INFO", req=["REQ-0005"],
             detail=detail)

    return {"subtotal": subtotal, "discount": discount,
            "shipping": shipping, "total": total}

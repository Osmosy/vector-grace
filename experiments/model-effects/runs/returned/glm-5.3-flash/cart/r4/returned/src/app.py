# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи cart</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes>APP.CART.LINE APP.COUPON.APPLIED APP.COUPON.REJECTED APP.MEMBER.DISCOUNT APP.SHIPPING APP.SUBTOTAL APP.TOTAL</log-codes>
# </module-contract>
import math

from src.log import emit

_COUPONS = {"SALE10": 0.10}


def compute(data):
    items = data.get("items") or []
    coupon = data.get("coupon")
    member = bool(data.get("member"))

    subtotal = sum(int(i["price"]) * int(i["qty"]) for i in items)

    discount = 0
    if coupon is not None and coupon in _COUPONS:
        discount = math.floor(subtotal * _COUPONS[coupon])
    elif member and subtotal > 0:
        discount = math.floor(subtotal * 0.05)

    after = subtotal - discount
    empty = subtotal == 0
    shipping = 0 if (after >= 3000 or empty) else 300
    total = after + shipping

    return {
        "subtotal": subtotal,
        "discount": discount,
        "shipping": shipping,
        "total": total,
    }


def prove(data, result):
    items = data.get("items") or []
    coupon = data.get("coupon")
    member = bool(data.get("member"))

    for i in items:
        emit("M-APP", "APP.CART.LINE", "c-1", level="INFO", req=["REQ-0001"],
             detail={"sku": i["sku"], "price": int(i["price"]),
                     "qty": int(i["qty"]),
                     "line_sum": int(i["price"]) * int(i["qty"])})

    emit("M-APP", "APP.SUBTOTAL", "c-1", level="INFO", req=["REQ-0001"],
         detail={"subtotal": result["subtotal"]})

    has_coupon = coupon is not None and coupon in _COUPONS
    has_member_discount = not has_coupon and member and result["subtotal"] > 0

    if has_coupon:
        emit("M-APP", "APP.COUPON.APPLIED", "c-1", level="INFO", req=["REQ-0002"],
             detail={"coupon": coupon, "subtotal": result["subtotal"],
                     "discount": result["discount"]})
    elif coupon is not None:
        emit("M-APP", "APP.COUPON.REJECTED", "c-1", level="INFO", req=["REQ-0002"],
             detail={"coupon": coupon})
    if has_member_discount:
        emit("M-APP", "APP.MEMBER.DISCOUNT", "c-1", level="INFO", req=["REQ-0003"],
             detail={"discount": result["discount"]})

    after = result["subtotal"] - result["discount"]
    emit("M-APP", "APP.SHIPPING", "c-1", level="INFO", req=["REQ-0004"],
         detail={"shipping": result["shipping"], "after_discount": after})

    empty = result["subtotal"] == 0
    emit("M-APP", "APP.TOTAL", "c-1", level="INFO",
         req=["REQ-0004", "REQ-0005"],
         detail={"subtotal": result["subtotal"], "discount": result["discount"],
                 "shipping": result["shipping"], "total": result["total"],
                 "empty_cart": empty,
                 "has_coupon_discount": has_coupon,
                 "has_member_discount": has_member_discount})


def solve(data):
    result = compute(data)
    prove(data, result)
    return result

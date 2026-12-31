# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи cart</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes>APP.COUPON.APPLIED APP.COUPON.CHECKED APP.DISCOUNT.FINAL APP.MEMBER.DISCOUNT APP.SHIPPING.CALCULATED APP.SUBTOTAL.CALCULATED APP.SUBTOTAL.LINE APP.TOTAL.CALCULATED</log-codes>
# </module-contract>
import math

from src.log import emit


def compute(data: dict) -> dict:
    items = data.get("items", [])
    lines = [{"sku": it["sku"], "price": it["price"], "qty": it["qty"],
              "line_total": it["price"] * it["qty"]} for it in items]
    subtotal = sum(l["line_total"] for l in lines)

    coupon = data.get("coupon")
    coupon_valid = coupon == "SALE10"
    if coupon_valid:
        discount = math.floor(subtotal * 0.10)
    elif data.get("member"):
        discount = math.floor(subtotal * 0.05)
    else:
        discount = 0

    after_discount = subtotal - discount
    empty_cart = subtotal == 0
    if empty_cart or after_discount >= 3000:
        shipping = 0
        free_reason = "empty_cart" if empty_cart else "threshold"
    else:
        shipping = 300
        free_reason = None

    total = after_discount + shipping
    return {
        "subtotal": subtotal,
        "discount": discount,
        "shipping": shipping,
        "total": total,
        "_lines": lines,
        "_coupon": coupon,
        "_coupon_valid": coupon_valid,
        "_member": bool(data.get("member")),
        "_after_discount": after_discount,
        "_empty_cart": empty_cart,
        "_free_reason": free_reason,
    }


def prove(data: dict, result: dict) -> None:
    subtotal = result["subtotal"]
    discount = result["discount"]
    shipping = result["shipping"]
    total = result["total"]

    for line in result["_lines"]:
        emit("M-APP", "APP.SUBTOTAL.LINE", "c-1", level="INFO", req=["REQ-0001"],
             detail={"sku": line["sku"], "price": line["price"], "qty": line["qty"],
                     "line_total": line["line_total"]})
    emit("M-APP", "APP.SUBTOTAL.CALCULATED", "c-1", level="INFO", req=["REQ-0001"],
         detail={"subtotal": subtotal})

    coupon = result["_coupon"]
    if result["_coupon_valid"]:
        emit("M-APP", "APP.COUPON.CHECKED", "c-1", level="INFO", req=["REQ-0002"],
             detail={"coupon": coupon, "valid": True})
        emit("M-APP", "APP.COUPON.APPLIED", "c-1", level="INFO", req=["REQ-0002"],
             detail={"coupon": coupon, "percent": 10, "discount": discount})
    else:
        emit("M-APP", "APP.COUPON.CHECKED", "c-1", level="INFO", req=["REQ-0002"],
             detail={"coupon": coupon, "valid": False})

    member = result["_member"]
    coupon_applied = result["_coupon_valid"]
    if member and not coupon_applied:
        emit("M-APP", "APP.MEMBER.DISCOUNT", "c-1", level="INFO", req=["REQ-0003"],
             detail={"percent": 5, "coupon_applied": False, "discount": discount})
    emit("M-APP", "APP.DISCOUNT.FINAL", "c-1", level="INFO", req=["REQ-0002", "REQ-0003"],
         detail={"count": 1, "discount": discount})

    emit("M-APP", "APP.SHIPPING.CALCULATED", "c-1", level="INFO", req=["REQ-0004"],
         detail={"after_discount": result["_after_discount"],
                 "empty_cart": result["_empty_cart"],
                 "free_reason": result["_free_reason"],
                 "shipping": shipping})

    emit("M-APP", "APP.TOTAL.CALCULATED", "c-1", level="INFO", req=["REQ-0005"],
         detail={"subtotal": subtotal, "discount": discount, "shipping": shipping,
                 "total": total, "integer": all(
                     isinstance(v, int) for v in (subtotal, discount, shipping, total))})


def solve(data: dict) -> dict:
    result = compute(data)
    prove(data, result)
    return {k: result[k] for k in ("subtotal", "discount", "shipping", "total")}

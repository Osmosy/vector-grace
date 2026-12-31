# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи cart</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes>APP.DISCOUNT.COMPUTED APP.ITEM.PRICED APP.SHIPPING.COMPUTED APP.SUBTOTAL.COMPUTED APP.TOTAL.COMPUTED</log-codes>
# </module-contract>
from src.log import emit


def solve(data: dict) -> dict:
    items = data.get("items") or []
    coupon = data.get("coupon")
    member = bool(data.get("member", False))

    subtotal = 0
    total_qty = 0

    for item in items:
        sku = item.get("sku")
        price = int(item.get("price", 0))
        qty = int(item.get("qty", 0))
        line_total = price * qty

        subtotal += line_total
        total_qty += qty

        emit(
            "M-APP",
            "APP.ITEM.PRICED",
            "c-1",
            level="INFO",
            req=["REQ-0001"],
            detail={
                "sku": sku,
                "price": price,
                "qty": qty,
                "lineTotal": line_total,
            },
        )

    emit(
        "M-APP",
        "APP.SUBTOTAL.COMPUTED",
        "c-1",
        level="INFO",
        req=["REQ-0001"],
        detail={
            "subtotal": subtotal,
            "itemCount": len(items),
            "totalQty": total_qty,
        },
    )

    coupon_valid = coupon == "SALE10"

    if coupon_valid:
        source = "coupon"
        percent = 10
        discount = subtotal * 10 // 100
    elif member:
        source = "member"
        percent = 5
        discount = subtotal * 5 // 100
    else:
        source = "none"
        percent = 0
        discount = 0

    emit(
        "M-APP",
        "APP.DISCOUNT.COMPUTED",
        "c-1",
        level="INFO",
        req=["REQ-0002", "REQ-0003"],
        detail={
            "coupon": coupon,
            "couponValid": coupon_valid,
            "member": member,
            "source": source,
            "percent": percent,
            "base": subtotal,
            "amount": discount,
        },
    )

    after_discount = subtotal - discount
    empty = len(items) == 0

    if empty:
        shipping = 0
        rule = "empty"
    elif after_discount >= 3000:
        shipping = 0
        rule = "free"
    else:
        shipping = 300
        rule = "standard"

    emit(
        "M-APP",
        "APP.SHIPPING.COMPUTED",
        "c-1",
        level="INFO",
        req=["REQ-0004"],
        detail={
            "afterDiscount": after_discount,
            "empty": empty,
            "rule": rule,
            "amount": shipping,
        },
    )

    total = subtotal - discount + shipping
    formula_delta = total - (subtotal - discount + shipping)

    emit(
        "M-APP",
        "APP.TOTAL.COMPUTED",
        "c-1",
        level="INFO",
        req=["REQ-0005"],
        detail={
            "subtotal": subtotal,
            "discount": discount,
            "shipping": shipping,
            "total": total,
            "formulaDelta": formula_delta,
        },
    )

    return {
        "subtotal": subtotal,
        "discount": discount,
        "shipping": shipping,
        "total": total,
    }

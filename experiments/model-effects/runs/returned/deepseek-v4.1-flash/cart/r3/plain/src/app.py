# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи cart</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes>APP.DISCOUNT APP.ITEM APP.SHIPPING APP.SUBTOTAL APP.TOTAL</log-codes>
# </module-contract>
from src.log import emit


def solve(data: dict) -> dict:
    items = data.get("items") or []
    coupon = data.get("coupon")
    member = bool(data.get("member", False))
    scenario = data.get("scenario", "default")

    item_records = []
    subtotal = 0
    for item in items:
        price = int(item["price"])
        qty = int(item["qty"])
        line_total = price * qty
        item_records.append(
            {
                "scenario": scenario,
                "sku": item["sku"],
                "price": price,
                "qty": qty,
                "line_total": line_total,
            }
        )
        subtotal += line_total

    for record in item_records:
        emit(
            "M-APP",
            "APP.ITEM",
            "c-1",
            level="INFO",
            req=["REQ-0001"],
            detail=record,
        )

    emit(
        "M-APP",
        "APP.SUBTOTAL",
        "c-1",
        level="INFO",
        req=["REQ-0001"],
        detail={
            "scenario": scenario,
            "item_count": len(items),
            "subtotal": subtotal,
        },
    )

    coupon_present = coupon is not None
    coupon_active = coupon == "SALE10"
    coupon_applied = False
    member_applied = False

    if coupon_active:
        discount = (subtotal * 10) // 100
        source = "COUPON"
        coupon_applied = True
    elif member:
        discount = (subtotal * 5) // 100
        source = "MEMBER"
        member_applied = True
    else:
        discount = 0
        source = "NONE"

    emit(
        "M-APP",
        "APP.DISCOUNT",
        "c-1",
        level="INFO",
        req=["REQ-0002", "REQ-0003"],
        detail={
            "scenario": scenario,
            "member": member,
            "coupon_present": coupon_present,
            "coupon": coupon,
            "coupon_active": coupon_active,
            "subtotal": subtotal,
            "discount": discount,
            "source": source,
            "applied": discount > 0,
            "coupon_applied": coupon_applied,
            "member_applied": member_applied,
            "stacked": False,
        },
    )

    post_discount = subtotal - discount
    empty = len(items) == 0

    if empty:
        shipping = 0
    elif post_discount >= 3000:
        shipping = 0
    else:
        shipping = 300

    emit(
        "M-APP",
        "APP.SHIPPING",
        "c-1",
        level="INFO",
        req=["REQ-0004"],
        detail={
            "scenario": scenario,
            "empty": empty,
            "post_discount": post_discount,
            "shipping": shipping,
        },
    )

    total = subtotal - discount + shipping
    balance_delta = total - (subtotal - discount + shipping)

    emit(
        "M-APP",
        "APP.TOTAL",
        "c-1",
        level="INFO",
        req=["REQ-0005"],
        detail={
            "scenario": scenario,
            "subtotal": subtotal,
            "discount": discount,
            "shipping": shipping,
            "total": total,
            "balance_delta": balance_delta,
        },
    )

    return {
        "subtotal": subtotal,
        "discount": discount,
        "shipping": shipping,
        "total": total,
    }

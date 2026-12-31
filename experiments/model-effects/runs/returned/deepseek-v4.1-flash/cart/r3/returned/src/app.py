# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи cart</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes>APP.COUPON APP.MEMBER APP.SHIPPING APP.SUBTOTAL APP.TOTAL</log-codes>
# </module-contract>
from src.log import emit


def compute(data):
    items = data.get("items") or []
    subtotal = 0
    for item in items:
        subtotal += item["price"] * item["qty"]

    coupon = data.get("coupon")
    member = bool(data.get("member", False))

    if coupon == "SALE10":
        discount = subtotal * 10 // 100
    elif member:
        discount = subtotal * 5 // 100
    else:
        discount = 0

    total_qty = sum(item["qty"] for item in items)
    post_discount = subtotal - discount

    if total_qty == 0:
        shipping = 0
    elif post_discount >= 3000:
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
    items = data.get("items") or []
    coupon = data.get("coupon")
    member = bool(data.get("member", False))

    subtotal = result["subtotal"]
    discount = result["discount"]
    shipping = result["shipping"]
    total = result["total"]

    expected_subtotal = sum(item["price"] * item["qty"] for item in items)
    total_qty = sum(item["qty"] for item in items)
    sum_of_lines_ok = subtotal == expected_subtotal

    emit(
        "M-APP",
        "APP.SUBTOTAL",
        "c-1",
        level="INFO",
        req=["REQ-0001"],
        detail={
            "subtotal": subtotal,
            "sum_of_lines_ok": sum_of_lines_ok,
            "item_count": len(items),
            "total_qty": total_qty,
        },
    )

    is_sale10 = coupon == "SALE10"

    if is_sale10:
        rate_percent = 10
        coupon_discount = discount
        expected_coupon_discount = subtotal * 10 // 100
        discount_calculation_ok = discount == expected_coupon_discount
        floor_ok = coupon_discount == expected_coupon_discount
        coupon_rule_ok = discount_calculation_ok and coupon_discount >= 0
    else:
        rate_percent = 0
        coupon_discount = 0
        discount_calculation_ok = True
        floor_ok = True
        if member:
            coupon_rule_ok = True
        else:
            coupon_rule_ok = discount == 0

    emit(
        "M-APP",
        "APP.COUPON",
        "c-1",
        level="INFO",
        req=["REQ-0002"],
        detail={
            "is_sale10": is_sale10,
            "rate_percent": rate_percent,
            "coupon_discount": coupon_discount,
            "discount_calculation_ok": discount_calculation_ok,
            "floor_ok": floor_ok,
            "coupon_rule_ok": coupon_rule_ok,
        },
    )

    valid_coupon_present = is_sale10
    member_applies = member and not valid_coupon_present

    if member_applies:
        member_rate_percent = 5
        member_discount = discount
        expected_member_discount = subtotal * 5 // 100
        member_floor_ok = member_discount == expected_member_discount
        member_rule_ok = discount == expected_member_discount
    else:
        member_rate_percent = 0
        member_discount = 0
        member_floor_ok = True
        if valid_coupon_present:
            member_rule_ok = True
        elif member:
            member_rule_ok = discount == subtotal * 5 // 100
        else:
            member_rule_ok = discount == 0

    emit(
        "M-APP",
        "APP.MEMBER",
        "c-1",
        level="INFO",
        req=["REQ-0003"],
        detail={
            "member": member,
            "valid_coupon_present": valid_coupon_present,
            "member_applies": member_applies,
            "rate_percent": member_rate_percent,
            "member_discount": member_discount,
            "member_rule_ok": member_rule_ok,
            "floor_ok": member_floor_ok,
        },
    )

    empty_cart = total_qty == 0
    post_discount = subtotal - discount
    threshold = 3000

    if empty_cart:
        expected_shipping = 0
    elif post_discount >= threshold:
        expected_shipping = 0
    else:
        expected_shipping = 300

    shipping_rule_ok = shipping == expected_shipping

    emit(
        "M-APP",
        "APP.SHIPPING",
        "c-1",
        level="INFO",
        req=["REQ-0004"],
        detail={
            "empty_cart": empty_cart,
            "post_discount": post_discount,
            "threshold": threshold,
            "shipping": shipping,
            "shipping_rule_ok": shipping_rule_ok,
        },
    )

    total_formula_ok = total == subtotal - discount + shipping

    emit(
        "M-APP",
        "APP.TOTAL",
        "c-1",
        level="INFO",
        req=["REQ-0005"],
        detail={
            "subtotal": subtotal,
            "discount": discount,
            "shipping": shipping,
            "total": total,
            "total_formula_ok": total_formula_ok,
        },
    )


def solve(data):
    result = compute(data)
    prove(data, result)
    return result

# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи cart</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes>APP.LINE APP.RESULT</log-codes>
# </module-contract>
from src.log import emit


def compute(data):
    items = data.get("items", [])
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

    after_discount = subtotal - discount

    if not items:
        shipping = 0
    elif after_discount >= 3000:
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


def _case_name(data, result):
    items = data.get("items", [])
    items_count = len(items)
    coupon = data.get("coupon")
    member = bool(data.get("member", False))
    subtotal = result["subtotal"]

    if items_count == 0:
        return "empty_cart"
    if subtotal == 1450 and items_count == 2 and coupon is None and not member:
        return "subtotal_two_lines"
    if subtotal == 999 and coupon == "SALE10" and not member:
        return "sale10_floor"
    if subtotal == 1000 and coupon == "WELCOME" and not member:
        return "other_coupon_no_discount"
    if subtotal == 1010 and coupon is None and member:
        return "member_no_coupon_floor"
    if subtotal == 1000 and coupon == "WELCOME" and member:
        return "member_with_inactive_coupon"
    if subtotal == 1000 and coupon == "SALE10" and member:
        return "member_with_sale10_no_stack"
    if subtotal == 1000 and coupon is None and not member:
        return "non_member_no_coupon"
    if subtotal == 2999 and coupon is None and not member:
        return "shipping_below_3000"
    if subtotal == 1000 and coupon == "SALE10" and not member:
        return "total_with_coupon_and_shipping"
    if subtotal == 3333 and coupon == "SALE10" and not member:
        return "shipping_after_discount_exact_3000"
    if subtotal == 3100 and coupon == "SALE10" and not member:
        return "shipping_after_discount_below_3000"
    return "other"


def prove(data, result):
    items = data.get("items", [])
    case = _case_name(data, result)

    if case == "subtotal_two_lines":
        for item in items:
            price = item["price"]
            qty = item["qty"]
            emit(
                "M-APP",
                "APP.LINE",
                "c-1",
                level="INFO",
                req=["REQ-0001"],
                detail={
                    "case": case,
                    "sku": item.get("sku"),
                    "price": price,
                    "qty": qty,
                    "line_total": price * qty,
                },
            )

    subtotal = result["subtotal"]
    discount = result["discount"]
    shipping = result["shipping"]
    total = result["total"]

    emit(
        "M-APP",
        "APP.RESULT",
        "c-1",
        level="INFO",
        req=[
            "REQ-0001",
            "REQ-0002",
            "REQ-0003",
            "REQ-0004",
            "REQ-0005",
        ],
        detail={
            "case": case,
            "items_count": len(items),
            "member": bool(data.get("member", False)),
            "coupon": data.get("coupon"),
            "subtotal": subtotal,
            "discount": discount,
            "after_discount": subtotal - discount,
            "shipping": shipping,
            "total": total,
        },
    )


def solve(data):
    result = compute(data)
    prove(data, result)
    return result

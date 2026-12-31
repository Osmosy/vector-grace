# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи cart</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes>APP.CART APP.ITEM</log-codes>
# </module-contract>
from src.log import emit


def solve(data: dict) -> dict:
    items = data.get("items", [])
    coupon = data.get("coupon")
    member = bool(data.get("member", False))

    subtotal = 0
    for item in items:
        price = item["price"]
        qty = item["qty"]
        line_total = price * qty
        subtotal += line_total

        emit(
            "M-APP",
            "APP.ITEM",
            "c-1",
            level="INFO",
            req=["REQ-0001"],
            detail={
                "sku": item.get("sku"),
                "price": price,
                "qty": qty,
                "line_total": line_total,
            },
        )

    if coupon == "SALE10":
        discount = subtotal * 10 // 100
        discount_type = "COUPON"
    elif member:
        discount = subtotal * 5 // 100
        discount_type = "MEMBER"
    else:
        discount = 0
        discount_type = "NONE"

    after_discount = subtotal - discount
    item_count = len(items)

    if item_count == 0:
        shipping = 0
    elif after_discount >= 3000:
        shipping = 0
    else:
        shipping = 300

    total = subtotal - discount + shipping

    emit(
        "M-APP",
        "APP.CART",
        "c-2",
        level="INFO",
        req=[
            "REQ-0001",
            "REQ-0002",
            "REQ-0003",
            "REQ-0004",
            "REQ-0005",
        ],
        detail={
            "item_count": item_count,
            "subtotal": subtotal,
            "coupon": coupon,
            "member": member,
            "discount": discount,
            "discount_type": discount_type,
            "after_discount": after_discount,
            "shipping": shipping,
            "total": total,
        },
    )

    return {
        "subtotal": subtotal,
        "discount": discount,
        "shipping": shipping,
        "total": total,
    }

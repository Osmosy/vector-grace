<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 3884, "completion_tokens": 7453, "total_tokens": 11337, "prompt_tokens_details": {"cached_tokens": 768}, "completion_tokens_details": {"reasoning_tokens": 6121}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00988301, "allowance": 0.0059298, "tokens": {"input": 3116, "output": 7453, "reasoning": 6121, "cache_read": 768, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from src.log import emit


def compute(data):
    items = data.get("items") or []
    subtotal = sum(item["price"] * item["qty"] for item in items)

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


def prove(data, result):
    items = data.get("items") or []
    subtotal_result = result.get("subtotal")
    discount_result = result.get("discount")
    shipping_result = result.get("shipping")
    total_result = result.get("total")

    for item in items:
        line_total = item["price"] * item["qty"]
        emit(
            "M-APP",
            "APP.ITEMTOTAL",
            "c-1",
            level="INFO",
            req=["REQ-0001"],
            detail={
                "sku": item.get("sku"),
                "line_total": line_total,
                "difference": line_total - item["price"] * item["qty"],
            },
        )

    expected_subtotal = sum(item["price"] * item["qty"] for item in items)
    emit(
        "M-APP",
        "APP.SUBTOTAL",
        "c-1",
        level="INFO",
        req=["REQ-0001"],
        detail={
            "subtotal": subtotal_result,
            "expected_subtotal": expected_subtotal,
            "difference": subtotal_result - expected_subtotal,
        },
    )

    coupon = data.get("coupon")
    if coupon is not None:
        valid_coupon = coupon == "SALE10"
        if valid_coupon:
            percent = 10
            coupon_discount = discount_result
            remainder = subtotal_result * percent - coupon_discount * 100
            emit(
                "M-APP",
                "APP.COUPONEVAL",
                "c-1",
                level="INFO",
                req=["REQ-0002"],
                detail={
                    "coupon": coupon,
                    "valid": True,
                    "percent": percent,
                    "discount": coupon_discount,
                    "remainder": remainder,
                },
            )
        else:
            emit(
                "M-APP",
                "APP.COUPONEVAL",
                "c-1",
                level="INFO",
                req=["REQ-0002"],
                detail={
                    "coupon": coupon,
                    "valid": False,
                    "percent": 0,
                    "discount": 0,
                },
            )

    member = bool(data.get("member", False))
    coupon_active = coupon == "SALE10"

    if coupon_active:
        source = "SALE10"
        percent = 10
    elif member:
        source = "MEMBER5"
        percent = 5
    else:
        source = "NONE"
        percent = 0

    remainder = subtotal_result * percent - discount_result * 100
    emit(
        "M-APP",
        "APP.DISCOUNTSELECT",
        "c-1",
        level="INFO",
        req=["REQ-0003"],
        detail={
            "member": member,
            "coupon_active": coupon_active,
            "source": source,
            "percent": percent,
            "discount": discount_result,
            "remainder": remainder,
            "member_discount_applied": source == "MEMBER5",
        },
    )

    empty_cart = len(items) == 0
    after_discount = subtotal_result - discount_result
    threshold_reached = after_discount >= 3000
    emit(
        "M-APP",
        "APP.SHIPPING",
        "c-1",
        level="INFO",
        req=["REQ-0004"],
        detail={
            "empty_cart": empty_cart,
            "after_discount": after_discount,
            "threshold_reached": threshold_reached,
            "shipping": shipping_result,
        },
    )

    total_difference = total_result - (
        subtotal_result - discount_result + shipping_result
    )
    emit(
        "M-APP",
        "APP.TOTAL",
        "c-1",
        level="INFO",
        req=["REQ-0005"],
        detail={
            "subtotal": subtotal_result,
            "discount": discount_result,
            "shipping": shipping_result,
            "total": total_result,
            "difference": total_difference,
        },
    )


def solve(data: dict) -> dict:
    result = compute(data)
    prove(data, result)
    return result
>>>
<<<FILE scenario.json
[
  {
    "items": [
      {"sku": "a", "price": 500, "qty": 2}
    ],
    "coupon": "SALE10",
    "member": false
  },
  {
    "items": [
      {"sku": "b", "price": 300, "qty": 2}
    ],
    "coupon": "BAD",
    "member": false
  },
  {
    "items": [
      {"sku": "c", "price": 1999, "qty": 1}
    ],
    "coupon": null,
    "member": true
  },
  {
    "items": [
      {"sku": "d", "price": 3000, "qty": 1}
    ],
    "coupon": null,
    "member": false
  },
  {
    "items": [],
    "coupon": null,
    "member": false
  }
]
>>>

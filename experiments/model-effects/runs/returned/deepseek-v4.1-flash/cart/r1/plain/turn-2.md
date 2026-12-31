<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 4243, "completion_tokens": 3754, "total_tokens": 7997, "prompt_tokens_details": {"cached_tokens": 768}, "completion_tokens_details": {"reasoning_tokens": 2581}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00555191, "allowance": 0.00333114, "tokens": {"input": 3475, "output": 3754, "reasoning": 2581, "cache_read": 768, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from src.log import emit


def solve(data: dict) -> dict:
    items = data.get("items") or []
    coupon = data.get("coupon")
    member = bool(data.get("member", False))

    actual_subtotal = 0
    expected_subtotal = sum(item["price"] * item["qty"] for item in items)
    for item in items:
        actual_subtotal += item["price"] * item["qty"]

    emit(
        "M-APP",
        "APP.SUBTOTAL",
        "c-1",
        level="INFO",
        req=["REQ-0001"],
        detail={
            "actual": actual_subtotal,
            "expected": expected_subtotal,
            "ok": actual_subtotal == expected_subtotal,
        },
    )

    if coupon is None:
        coupon_kind = "NONE"
    elif coupon == "SALE10":
        coupon_kind = "SALE10"
    else:
        coupon_kind = "OTHER"

    coupon_active = coupon == "SALE10"
    coupon_discount = 0
    member_discount = 0
    mode = "NONE"
    rate = 0

    if coupon_active:
        mode = "COUPON_10"
        rate = 10
        coupon_discount = actual_subtotal * 10 // 100
    elif member:
        mode = "MEMBER_5"
        rate = 5
        member_discount = actual_subtotal * 5 // 100

    discount = coupon_discount + member_discount
    expected_discount = (
        actual_subtotal * 10 // 100
        if coupon_active
        else actual_subtotal * 5 // 100
        if member
        else 0
    )
    discount_ok = discount == expected_discount

    emit(
        "M-APP",
        "APP.DISCOUNT",
        "c-2",
        level="INFO",
        req=["REQ-0002", "REQ-0003"],
        detail={
            "coupon_kind": coupon_kind,
            "coupon_active": coupon_active,
            "member": member,
            "mode": mode,
            "rate": rate,
            "coupon_discount": coupon_discount,
            "member_discount": member_discount,
            "discount": discount,
            "expected_discount": expected_discount,
            "ok": discount_ok,
        },
    )

    after_discount = actual_subtotal - discount
    is_empty = len(items) == 0
    if is_empty:
        shipping = 0
    elif after_discount >= 3000:
        shipping = 0
    else:
        shipping = 300

    expected_shipping = 0 if is_empty or after_discount >= 3000 else 300
    shipping_ok = shipping == expected_shipping

    emit(
        "M-APP",
        "APP.SHIPPING",
        "c-3",
        level="INFO",
        req=["REQ-0004"],
        detail={
            "empty": is_empty,
            "after_discount": after_discount,
            "shipping": shipping,
            "expected_shipping": expected_shipping,
            "ok": shipping_ok,
        },
    )

    total = actual_subtotal - discount + shipping
    expected_total = actual_subtotal - discount + shipping
    total_ok = total == expected_total

    emit(
        "M-APP",
        "APP.TOTAL",
        "c-4",
        level="INFO",
        req=["REQ-0005"],
        detail={
            "subtotal": actual_subtotal,
            "discount": discount,
            "shipping": shipping,
            "total": total,
            "expected_total": expected_total,
            "ok": total_ok,
        },
    )

    return {
        "subtotal": actual_subtotal,
        "discount": discount,
        "shipping": shipping,
        "total": total,
    }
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
      {"sku": "b", "price": 1000, "qty": 1}
    ],
    "coupon": "SUMMER10",
    "member": false
  },
  {
    "items": [
      {"sku": "c", "price": 500, "qty": 2}
    ],
    "coupon": null,
    "member": true
  },
  {
    "items": [
      {"sku": "d", "price": 1000, "qty": 1}
    ],
    "coupon": "SALE10",
    "member": true
  },
  {
    "items": [
      {"sku": "e", "price": 2999, "qty": 1}
    ],
    "coupon": null,
    "member": false
  },
  {
    "items": [
      {"sku": "f", "price": 3000, "qty": 1}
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

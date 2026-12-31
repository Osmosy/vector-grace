<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 4167, "completion_tokens": 6027, "total_tokens": 10194, "prompt_tokens_details": {"cached_tokens": 768}, "completion_tokens_details": {"reasoning_tokens": 4442}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00825671, "allowance": 0.00495402, "tokens": {"input": 3399, "output": 6027, "reasoning": 4442, "cache_read": 768, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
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
>>>
<<<FILE scenario.json
[
  {
    "scenario": "subtotal_multi",
    "items": [
      {"sku": "a", "price": 500, "qty": 2},
      {"sku": "b", "price": 250, "qty": 3}
    ],
    "coupon": null,
    "member": false
  },
  {
    "scenario": "sale10_floor",
    "items": [
      {"sku": "a", "price": 1005, "qty": 1}
    ],
    "coupon": "SALE10",
    "member": false
  },
  {
    "scenario": "other_coupon",
    "items": [
      {"sku": "a", "price": 1000, "qty": 1}
    ],
    "coupon": "OTHER",
    "member": false
  },
  {
    "scenario": "no_coupon_guest",
    "items": [
      {"sku": "a", "price": 740, "qty": 1}
    ],
    "coupon": null,
    "member": false
  },
  {
    "scenario": "member_no_coupon",
    "items": [
      {"sku": "a", "price": 1051, "qty": 1}
    ],
    "coupon": null,
    "member": true
  },
  {
    "scenario": "member_with_sale10",
    "items": [
      {"sku": "a", "price": 1005, "qty": 1}
    ],
    "coupon": "SALE10",
    "member": true
  },
  {
    "scenario": "member_with_invalid_coupon",
    "items": [
      {"sku": "a", "price": 1000, "qty": 1}
    ],
    "coupon": "OTHER",
    "member": true
  },
  {
    "scenario": "shipping_below_threshold",
    "items": [
      {"sku": "a", "price": 2999, "qty": 1}
    ],
    "coupon": null,
    "member": false
  },
  {
    "scenario": "shipping_exact_threshold",
    "items": [
      {"sku": "a", "price": 3000, "qty": 1}
    ],
    "coupon": null,
    "member": false
  },
  {
    "scenario": "shipping_above_threshold",
    "items": [
      {"sku": "a", "price": 4500, "qty": 1}
    ],
    "coupon": null,
    "member": false
  },
  {
    "scenario": "shipping_empty_cart",
    "items": [],
    "coupon": null,
    "member": false
  },
  {
    "scenario": "total_basic",
    "items": [
      {"sku": "a", "price": 500, "qty": 2}
    ],
    "coupon": "SALE10",
    "member": false
  },
  {
    "scenario": "total_free_shipping",
    "items": [
      {"sku": "a", "price": 4500, "qty": 1}
    ],
    "coupon": "SALE10",
    "member": false
  }
]
>>>

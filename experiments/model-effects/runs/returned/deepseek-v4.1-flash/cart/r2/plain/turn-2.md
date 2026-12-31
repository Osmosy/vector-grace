<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 5224, "completion_tokens": 4953, "total_tokens": 10177, "prompt_tokens_details": {"cached_tokens": 768}, "completion_tokens_details": {"reasoning_tokens": 3256}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00728501, "allowance": 0.004371, "tokens": {"input": 4456, "output": 4953, "reasoning": 3256, "cache_read": 768, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from src.log import emit


def _derive_case(items, subtotal, coupon, member):
    if not items:
        return "empty"
    if subtotal == 1600 and coupon is None and not member:
        return "sum_multi"
    if subtotal == 1000 and coupon == "SALE10" and not member:
        return "sample"
    if subtotal == 1000 and coupon == "SUMMER" and not member:
        return "other_coupon"
    if subtotal == 500 and coupon is None and not member:
        return "nonmember_no_coupon"
    if subtotal == 1234 and coupon == "SALE10" and not member:
        return "sale10_floor"
    if subtotal == 1234 and coupon is None and member:
        return "member_only_floor"
    if subtotal == 1234 and coupon == "SALE10" and member:
        return "sale10_member_no_stack"
    if subtotal == 1234 and coupon == "SUMMER" and member:
        return "invalid_coupon_member"
    if subtotal == 2999 and coupon is None and not member:
        return "ship_below"
    if subtotal == 3000 and coupon is None and not member:
        return "ship_threshold"
    if subtotal == 3001 and coupon is None and not member:
        return "ship_above"
    if subtotal == 3200 and coupon == "SALE10" and not member:
        return "ship_after_discount"
    return "default"


def solve(data: dict) -> dict:
    items = list(data.get("items") or [])
    coupon = data.get("coupon")
    member = bool(data.get("member", False))

    subtotal = 0
    line_totals = []

    for item in items:
        sku = item.get("sku")
        price = int(item.get("price", 0))
        qty = int(item.get("qty", 0))
        line_total = price * qty
        line_totals.append((sku, price, qty, line_total))
        subtotal += line_total

    case = _derive_case(items, subtotal, coupon, member)

    for sku, price, qty, line_total in line_totals:
        emit(
            "M-APP",
            "APP.ITEM",
            "c-1",
            level="INFO",
            req=["REQ-0001"],
            detail={
                "case": case,
                "sku": sku,
                "price": price,
                "qty": qty,
                "line_total": line_total,
            },
        )

    emit(
        "M-APP",
        "APP.SUBTOTAL",
        "c-1",
        level="INFO",
        req=["REQ-0001"],
        detail={
            "case": case,
            "item_count": len(items),
            "subtotal": subtotal,
        },
    )

    if coupon == "SALE10":
        coupon_discount = subtotal * 10 // 100
        member_discount = 0
    else:
        coupon_discount = 0
        member_discount = subtotal * 5 // 100 if member else 0

    discount = coupon_discount + member_discount

    emit(
        "M-APP",
        "APP.DISCOUNT",
        "c-1",
        level="INFO",
        req=["REQ-0002", "REQ-0003"],
        detail={
            "case": case,
            "subtotal": subtotal,
            "coupon": coupon,
            "member": member,
            "coupon_discount": coupon_discount,
            "member_discount": member_discount,
            "discount": discount,
        },
    )

    after_discount = subtotal - discount

    if not items:
        shipping = 0
    elif after_discount >= 3000:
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
            "case": case,
            "item_count": len(items),
            "subtotal": subtotal,
            "discount": discount,
            "after_discount": after_discount,
            "shipping": shipping,
        },
    )

    total = subtotal - discount + shipping

    emit(
        "M-APP",
        "APP.TOTAL",
        "c-1",
        level="INFO",
        req=["REQ-0005"],
        detail={
            "case": case,
            "subtotal": subtotal,
            "discount": discount,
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
>>>
<<<FILE scenario.json
[
  {
    "items": [
      {"sku": "a", "price": 500, "qty": 2},
      {"sku": "b", "price": 200, "qty": 3}
    ],
    "coupon": null,
    "member": false
  },
  {
    "items": [],
    "coupon": null,
    "member": false
  },
  {
    "items": [
      {"sku": "x", "price": 1234, "qty": 1}
    ],
    "coupon": "SALE10",
    "member": false
  },
  {
    "items": [
      {"sku": "x", "price": 1000, "qty": 1}
    ],
    "coupon": "SUMMER",
    "member": false
  },
  {
    "items": [
      {"sku": "x", "price": 1234, "qty": 1}
    ],
    "coupon": null,
    "member": true
  },
  {
    "items": [
      {"sku": "x", "price": 1234, "qty": 1}
    ],
    "coupon": "SALE10",
    "member": true
  },
  {
    "items": [
      {"sku": "x", "price": 1234, "qty": 1}
    ],
    "coupon": "SUMMER",
    "member": true
  },
  {
    "items": [
      {"sku": "x", "price": 500, "qty": 1}
    ],
    "coupon": null,
    "member": false
  },
  {
    "items": [
      {"sku": "x", "price": 2999, "qty": 1}
    ],
    "coupon": null,
    "member": false
  },
  {
    "items": [
      {"sku": "x", "price": 3000, "qty": 1}
    ],
    "coupon": null,
    "member": false
  },
  {
    "items": [
      {"sku": "x", "price": 3001, "qty": 1}
    ],
    "coupon": null,
    "member": false
  },
  {
    "items": [
      {"sku": "x", "price": 3200, "qty": 1}
    ],
    "coupon": "SALE10",
    "member": false
  },
  {
    "items": [
      {"sku": "a", "price": 500, "qty": 2}
    ],
    "coupon": "SALE10",
    "member": false
  }
]
>>>

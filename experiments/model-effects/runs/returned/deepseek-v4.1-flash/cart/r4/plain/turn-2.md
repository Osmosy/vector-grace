<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 4896, "completion_tokens": 4151, "total_tokens": 9047, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 768, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 2732, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0031121, "allowance": 0.00186726, "tokens": {"input": 4128, "output": 4151, "reasoning": 2732, "cache_read": 768, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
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
>>>
<<<FILE scenario.json
[
  {
    "items": [
      {"sku": "a", "price": 500, "qty": 2},
      {"sku": "b", "price": 150, "qty": 1}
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
      {"sku": "sale10-1000", "price": 1000, "qty": 1}
    ],
    "coupon": "SALE10",
    "member": false
  },
  {
    "items": [
      {"sku": "sale10-1055", "price": 1055, "qty": 1}
    ],
    "coupon": "SALE10",
    "member": false
  },
  {
    "items": [
      {"sku": "other10-1000", "price": 1000, "qty": 1}
    ],
    "coupon": "OTHER10",
    "member": false
  },
  {
    "items": [
      {"sku": "plain-1000", "price": 1000, "qty": 1}
    ],
    "coupon": null,
    "member": false
  },
  {
    "items": [
      {"sku": "member-1055", "price": 1055, "qty": 1}
    ],
    "coupon": null,
    "member": true
  },
  {
    "items": [
      {"sku": "member-other10-1055", "price": 1055, "qty": 1}
    ],
    "coupon": "OTHER10",
    "member": true
  },
  {
    "items": [
      {"sku": "member-sale10-1000", "price": 1000, "qty": 1}
    ],
    "coupon": "SALE10",
    "member": true
  },
  {
    "items": [
      {"sku": "boundary-2999", "price": 2999, "qty": 1}
    ],
    "coupon": null,
    "member": false
  },
  {
    "items": [
      {"sku": "boundary-3000", "price": 3000, "qty": 1}
    ],
    "coupon": null,
    "member": false
  },
  {
    "items": [
      {"sku": "sale10-3300", "price": 3300, "qty": 1}
    ],
    "coupon": "SALE10",
    "member": false
  },
  {
    "items": [
      {"sku": "member-3600", "price": 3600, "qty": 1}
    ],
    "coupon": null,
    "member": true
  }
]
>>>

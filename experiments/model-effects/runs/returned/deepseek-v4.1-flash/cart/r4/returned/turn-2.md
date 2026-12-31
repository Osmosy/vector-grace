<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 4342, "completion_tokens": 6619, "total_tokens": 10961, "prompt_tokens_details": {"cached_tokens": 768}, "completion_tokens_details": {"reasoning_tokens": 4928}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0045098, "allowance": 0.00270588, "tokens": {"input": 3574, "output": 6619, "reasoning": 4928, "cache_read": 768, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from src.log import emit


def compute(data: dict) -> dict:
    items = data.get("items") or []
    subtotal = sum(int(item["price"]) * int(item["qty"]) for item in items)
    coupon = data.get("coupon")
    member = bool(data.get("member"))

    if coupon == "SALE10":
        discount = subtotal * 10 // 100
    elif member:
        discount = subtotal * 5 // 100
    else:
        discount = 0

    if len(items) == 0:
        shipping = 0
    elif subtotal - discount >= 3000:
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


def prove(data: dict, result: dict) -> None:
    items = data.get("items") or []
    subtotal = result["subtotal"]
    coupon = data.get("coupon")
    member = bool(data.get("member"))
    empty_cart = len(items) == 0

    sum_line_totals = 0
    for item in items:
        price = int(item["price"])
        qty = int(item["qty"])
        line_total = price * qty
        sum_line_totals += line_total
        emit(
            "M-APP",
            "APP.ITEM.PRICED",
            "c-1",
            level="INFO",
            req=["REQ-0001"],
            detail={
                "formula": "PRICE_TIMES_QTY",
                "price": price,
                "qty": qty,
                "line_total": line_total,
            },
        )

    emit(
        "M-APP",
        "APP.SUBTOTAL.COMPUTED",
        "c-1",
        level="INFO",
        req=["REQ-0001"],
        detail={
            "rule": "SUM_ITEM_LINE_TOTALS",
            "subtotal": subtotal,
            "item_count": len(items),
            "reconciles_line_totals": sum_line_totals == subtotal,
        },
    )

    coupon_active = coupon == "SALE10"
    if coupon == "SALE10":
        raw_discount = subtotal * 10 / 100
        remainder_dropped = (subtotal * 10) % 100 != 0
        emit(
            "M-APP",
            "APP.COUPON.DISCOUNT_APPLIED",
            "c-1",
            level="INFO",
            req=["REQ-0002"],
            detail={
                "coupon": "SALE10",
                "percent": 10,
                "base": "subtotal",
                "rounding": "floor",
                "discount": result["discount"],
                "raw_discount": raw_discount,
                "remainder_dropped": remainder_dropped,
            },
        )
    elif coupon is None:
        emit(
            "M-APP",
            "APP.COUPON.DISCOUNT_SKIPPED",
            "c-1",
            level="INFO",
            req=["REQ-0002"],
            detail={
                "reason": "NO_COUPON",
                "coupon": None,
            },
        )
    else:
        emit(
            "M-APP",
            "APP.COUPON.DISCOUNT_SKIPPED",
            "c-1",
            level="INFO",
            req=["REQ-0002"],
            detail={
                "reason": "UNKNOWN_COUPON",
                "coupon": coupon,
            },
        )

    if member:
        if coupon_active:
            emit(
                "M-APP",
                "APP.MEMBER.DISCOUNT_SKIPPED",
                "c-1",
                level="INFO",
                req=["REQ-0003"],
                detail={
                    "reason": "ACTIVE_COUPON",
                    "is_member": True,
                },
            )
        else:
            raw_discount = subtotal * 5 / 100
            remainder_dropped = (subtotal * 5) % 100 != 0
            emit(
                "M-APP",
                "APP.MEMBER.DISCOUNT_APPLIED",
                "c-1",
                level="INFO",
                req=["REQ-0003"],
                detail={
                    "percent": 5,
                    "base": "subtotal",
                    "rounding": "floor",
                    "coupon_active": False,
                    "is_member": True,
                    "discount": result["discount"],
                    "raw_discount": raw_discount,
                    "remainder_dropped": remainder_dropped,
                },
            )

    post_discount = subtotal - result["discount"]
    threshold_met = post_discount >= 3000
    shipping_detail = {
        "base": "subtotal_minus_discount",
        "post_discount": post_discount,
        "threshold": 3000,
        "threshold_operator": "GTE",
        "threshold_met": threshold_met,
        "empty_cart": empty_cart,
        "shipping": result["shipping"],
    }
    if empty_cart:
        shipping_detail["reason"] = "EMPTY_CART"

    emit(
        "M-APP",
        "APP.SHIPPING.COMPUTED",
        "c-1",
        level="INFO",
        req=["REQ-0004"],
        detail=shipping_detail,
    )

    relation_ok = (
        result["total"]
        == result["subtotal"] - result["discount"] + result["shipping"]
    )
    emit(
        "M-APP",
        "APP.TOTAL.COMPUTED",
        "c-1",
        level="INFO",
        req=["REQ-0005"],
        detail={
            "formula": "SUBTOTAL_MINUS_DISCOUNT_PLUS_SHIPPING",
            "subtotal": result["subtotal"],
            "discount": result["discount"],
            "shipping": result["shipping"],
            "total": result["total"],
            "relation_ok": relation_ok,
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
    "items": [{"sku": "a", "price": 500, "qty": 2}],
    "coupon": "SALE10",
    "member": false
  },
  {
    "items": [{"sku": "b", "price": 1055, "qty": 1}],
    "coupon": "SALE10",
    "member": true
  },
  {
    "items": [{"sku": "c", "price": 500, "qty": 1}],
    "coupon": "OTHER",
    "member": false
  },
  {
    "items": [{"sku": "d", "price": 1055, "qty": 1}],
    "coupon": null,
    "member": true
  },
  {
    "items": [{"sku": "e", "price": 3000, "qty": 1}],
    "coupon": null,
    "member": false
  },
  {
    "items": [{"sku": "f", "price": 4000, "qty": 1}],
    "coupon": "SALE10",
    "member": false
  },
  {
    "items": [],
    "coupon": null,
    "member": false
  }
]
>>>

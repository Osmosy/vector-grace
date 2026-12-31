<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 4733, "completion_tokens": 2927, "total_tokens": 7660, "prompt_tokens_details": {"cached_tokens": 768}, "completion_tokens_details": {"reasoning_tokens": 2001}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00235325, "allowance": 0.00141195, "tokens": {"input": 3965, "output": 2927, "reasoning": 2001, "cache_read": 768, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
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
>>>
<<<FILE scenario.json
[
  {
    "items": [
      {"sku": "a", "price": 500, "qty": 2},
      {"sku": "b", "price": 5, "qty": 1}
    ],
    "coupon": "SALE10",
    "member": false
  },
  {
    "items": [
      {"sku": "c", "price": 1000, "qty": 1}
    ],
    "coupon": "SAVE20",
    "member": false
  },
  {
    "items": [
      {"sku": "a", "price": 500, "qty": 2},
      {"sku": "b", "price": 5, "qty": 1}
    ],
    "coupon": null,
    "member": true
  },
  {
    "items": [
      {"sku": "a", "price": 500, "qty": 2},
      {"sku": "b", "price": 5, "qty": 1}
    ],
    "coupon": "SALE10",
    "member": true
  },
  {
    "items": [
      {"sku": "a", "price": 500, "qty": 2},
      {"sku": "b", "price": 5, "qty": 1}
    ],
    "coupon": "SAVE20",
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
    "items": [
      {"sku": "d", "price": 3000, "qty": 1}
    ],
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

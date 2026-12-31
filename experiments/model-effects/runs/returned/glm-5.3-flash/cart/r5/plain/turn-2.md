<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 2666, "completion_tokens": 1509, "total_tokens": 4175, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 535}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0011544, "allowance": 0.0011544, "tokens": {"input": 2666, "output": 1509, "reasoning": 535, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
import math

from src.log import emit

MID = "M-APP"


def solve(data: dict) -> dict:
    items = data.get("items") or []
    coupon = data.get("coupon")
    member = bool(data.get("member"))

    subtotal = 0
    for it in items:
        subtotal += int(it.get("price", 0)) * int(it.get("qty", 0))
    emit(MID, "APP.SUBTOTAL", "c-1", level="INFO", req=["REQ-0001"],
         detail={"subtotal": subtotal, "items_count": len(items)})

    discount = 0
    source = None
    if coupon == "SALE10":
        discount = math.floor(subtotal * 10 / 100)
        source = "coupon"
        emit(MID, "APP.DISCOUNT", "c-1", level="INFO", req=["REQ-0002"],
             detail={"source": "coupon", "coupon": "SALE10", "discount": discount})
    elif coupon is not None:
        emit(MID, "APP.COUPON_REJECTED", "c-1", level="INFO", req=["REQ-0002"],
             detail={"coupon": coupon})
        discount = 0
    elif member:
        discount = math.floor(subtotal * 5 / 100)
        source = "member"
        emit(MID, "APP.DISCOUNT", "c-1", level="INFO", req=["REQ-0003"],
             detail={"source": "member", "discount": discount})

    if not items:
        shipping = 0
        emit(MID, "APP.SHIPPING", "c-1", level="INFO", req=["REQ-0004"],
             detail={"shipping": 0, "empty": True, "free": False})
    elif subtotal - discount >= 3000:
        shipping = 0
        emit(MID, "APP.SHIPPING", "c-1", level="INFO", req=["REQ-0004"],
             detail={"shipping": 0, "empty": False, "free": True})
    else:
        shipping = 300
        emit(MID, "APP.SHIPPING", "c-1", level="INFO", req=["REQ-0004"],
             detail={"shipping": 300, "empty": False, "free": False})

    total = subtotal - discount + shipping
    emit(MID, "APP.TOTAL", "c-1", level="INFO", req=["REQ-0005"],
         detail={"subtotal": subtotal, "discount": discount,
                 "shipping": shipping, "total": total})

    return {"subtotal": subtotal, "discount": discount,
            "shipping": shipping, "total": total}
>>>

<<<FILE scenario.json
[
  {"name": "example", "data": {"items": [{"sku": "a", "price": 500, "qty": 2}], "coupon": "SALE10", "member": false}},
  {"name": "coupon_floor", "data": {"items": [{"sku": "a", "price": 999, "qty": 1}], "coupon": "SALE10", "member": false}},
  {"name": "bad_coupon", "data": {"items": [{"sku": "a", "price": 500, "qty": 1}], "coupon": "MYSTERY", "member": false}},
  {"name": "member_no_coupon", "data": {"items": [{"sku": "a", "price": 999, "qty": 1}], "coupon": null, "member": true}},
  {"name": "member_with_coupon", "data": {"items": [{"sku": "a", "price": 500, "qty": 2}], "coupon": "SALE10", "member": true}},
  {"name": "no_discount", "data": {"items": [{"sku": "a", "price": 500, "qty": 1}], "coupon": null, "member": false}},
  {"name": "free_shipping", "data": {"items": [{"sku": "a", "price": 3200, "qty": 1}], "coupon": null, "member": false}},
  {"name": "free_shipping_edge", "data": {"items": [{"sku": "a", "price": 3000, "qty": 1}], "coupon": null, "member": false}},
  {"name": "empty_cart", "data": {"items": [], "coupon": null, "member": false}}
]
>>>


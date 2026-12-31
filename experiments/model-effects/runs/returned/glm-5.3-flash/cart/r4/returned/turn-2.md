<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 2601, "completion_tokens": 1598, "total_tokens": 4199, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 636}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00118915, "allowance": 0.00118915, "tokens": {"input": 2601, "output": 1598, "reasoning": 636, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
import math

from src.log import emit

_COUPONS = {"SALE10": 0.10}


def compute(data):
    items = data.get("items") or []
    coupon = data.get("coupon")
    member = bool(data.get("member"))

    subtotal = sum(int(i["price"]) * int(i["qty"]) for i in items)

    discount = 0
    if coupon is not None and coupon in _COUPONS:
        discount = math.floor(subtotal * _COUPONS[coupon])
    elif member and subtotal > 0:
        discount = math.floor(subtotal * 0.05)

    after = subtotal - discount
    empty = subtotal == 0
    shipping = 0 if (after >= 3000 or empty) else 300
    total = after + shipping

    return {
        "subtotal": subtotal,
        "discount": discount,
        "shipping": shipping,
        "total": total,
    }


def prove(data, result):
    items = data.get("items") or []
    coupon = data.get("coupon")
    member = bool(data.get("member"))

    subtotal = sum(int(i["price"]) * int(i["qty"]) for i in items)

    for i in items:
        emit("M-APP", "APP.CART.LINE", "c-1", level="INFO", req=["REQ-0001"],
             detail={"sku": i["sku"], "price": int(i["price"]),
                     "qty": int(i["qty"]),
                     "line_sum": int(i["price"]) * int(i["qty"])})

    emit("M-APP", "APP.SUBTOTAL", "c-1", level="INFO", req=["REQ-0001"],
         detail={"subtotal": result["subtotal"]})

    if coupon is not None and coupon in _COUPONS:
        emit("M-APP", "APP.COUPON.APPLIED", "c-1", level="INFO", req=["REQ-0002"],
             detail={"coupon": coupon, "subtotal": result["subtotal"],
                     "discount": result["discount"]})
    elif coupon is not None:
        emit("M-APP", "APP.COUPON.REJECTED", "c-1", level="INFO", req=["REQ-0002"],
             detail={"coupon": coupon})
    elif member and subtotal > 0:
        emit("M-APP", "APP.MEMBER.DISCOUNT", "c-1", level="INFO", req=["REQ-0003"],
             detail={"discount": result["discount"]})

    after = result["subtotal"] - result["discount"]
    emit("M-APP", "APP.SHIPPING", "c-1", level="INFO", req=["REQ-0004"],
         detail={"shipping": result["shipping"], "after_discount": after})

    empty = result["subtotal"] == 0
    emit("M-APP", "APP.TOTAL", "c-1", level="INFO",
         req=["REQ-0004", "REQ-0005"],
         detail={"subtotal": result["subtotal"], "discount": result["discount"],
                 "shipping": result["shipping"], "total": result["total"],
                 "empty_cart": empty})


def solve(data):
    result = compute(data)
    prove(data, result)
    return result
>>>

<<<FILE scenario.json
[
  {"items": [{"sku": "a", "price": 500, "qty": 2}], "coupon": "SALE10", "member": false},
  {"items": [{"sku": "a", "price": 500, "qty": 2}], "coupon": "BOGUS", "member": false},
  {"items": [{"sku": "a", "price": 500, "qty": 2}], "coupon": null, "member": true},
  {"items": [{"sku": "a", "price": 500, "qty": 2}], "coupon": "SALE10", "member": true},
  {"items": [{"sku": "a", "price": 500, "qty": 2}], "coupon": null, "member": false},
  {"items": [{"sku": "b", "price": 333, "qty": 3}], "coupon": "SALE10", "member": false},
  {"items": [{"sku": "c", "price": 5000, "qty": 1}], "coupon": null, "member": false},
  {"items": [], "coupon": null, "member": false}
]
>>>

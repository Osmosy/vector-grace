<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 2226, "completion_tokens": 2595, "total_tokens": 4821, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 1831}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0016314, "allowance": 0.0016314, "tokens": {"input": 2226, "output": 2595, "reasoning": 1831, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
def compute(data):
    items = data.get("items") or []
    coupon = data.get("coupon")
    member = bool(data.get("member"))

    subtotal = 0
    for it in items:
        subtotal += it["price"] * it["qty"]

    if coupon == "SALE10":
        discount = subtotal * 10 // 100
    elif member:
        discount = subtotal * 5 // 100
    else:
        discount = 0

    after = subtotal - discount

    if not items:
        shipping = 0
    elif after >= 3000:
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
    from src.log import emit

    items = data.get("items") or []
    coupon = data.get("coupon")
    member = bool(data.get("member"))

    subtotal = result["subtotal"]
    discount = result["discount"]
    shipping = result["shipping"]
    total = result["total"]

    emit("M-APP", "APP.SUBTOTAL", "c-1", level="INFO", req=["REQ-0001"],
         detail={"subtotal": subtotal, "items_sum": subtotal})

    if coupon == "SALE10":
        emit("M-APP", "APP.COUPON_DISCOUNT", "c-2", level="INFO", req=["REQ-0002"],
             detail={"coupon": coupon, "discount": discount})
    elif coupon is not None:
        emit("M-APP", "APP.COUPON_REJECTED", "c-3", level="INFO", req=["REQ-0002"],
             detail={"coupon": coupon})

    if member and coupon != "SALE10":
        emit("M-APP", "APP.MEMBER_DISCOUNT", "c-4", level="INFO", req=["REQ-0003"],
             detail={"member": True, "discount": discount})

    if not items:
        reason = "empty_cart"
    elif shipping == 0:
        reason = "threshold"
    else:
        reason = "standard"
    emit("M-APP", "APP.SHIPPING", "c-5", level="INFO", req=["REQ-0004"],
         detail={"shipping": shipping, "reason": reason,
                 "after_discount": subtotal - discount})

    emit("M-APP", "APP.TOTAL", "c-6", level="INFO", req=["REQ-0005"],
         detail={"subtotal": subtotal, "discount": discount,
                 "shipping": shipping, "total": total})


def solve(data: dict) -> dict:
    result = compute(data)
    prove(data, result)
    return result
>>>

<<<FILE scenario.json
[
  {"items": [{"sku": "a", "price": 500, "qty": 2}], "coupon": "SALE10", "member": true},
  {"items": [{"sku": "a", "price": 500, "qty": 2}], "coupon": null, "member": true},
  {"items": [{"sku": "a", "price": 100, "qty": 1}], "coupon": "BOGUS", "member": false},
  {"items": [{"sku": "b", "price": 1000, "qty": 3}], "coupon": null, "member": false},
  {"items": [], "coupon": null, "member": false}
]
>>>

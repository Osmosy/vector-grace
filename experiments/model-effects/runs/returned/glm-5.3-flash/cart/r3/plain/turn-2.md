<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 2272, "completion_tokens": 1197, "total_tokens": 3469, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 361}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0009393, "allowance": 0.0009393, "tokens": {"input": 2272, "output": 1197, "reasoning": 361, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from src.log import emit


def solve(data: dict) -> dict:
    items = data.get("items") or []
    coupon = data.get("coupon")
    member = bool(data.get("member"))

    if not items:
        emit("M-APP", "APP.CART.EMPTY", "c-1", level="INFO", req=["REQ-0004"],
             detail={})
        subtotal = 0
        discount = 0
        shipping = 0
        emit("M-APP", "APP.SHIPPING.COMPUTED", "c-1", level="INFO", req=["REQ-0004"],
             detail={"after_discount": 0, "shipping": 0})
        emit("M-APP", "APP.TOTAL.COMPUTED", "c-1", level="INFO", req=["REQ-0005"],
             detail={"subtotal": subtotal, "discount": discount,
                     "shipping": shipping, "total": 0})
        return {"subtotal": 0, "discount": 0, "shipping": 0, "total": 0}

    subtotal = sum(int(i["price"]) * int(i["qty"]) for i in items)
    emit("M-APP", "APP.SUBTOTAL.COMPUTED", "c-1", level="INFO", req=["REQ-0001"],
         detail={"subtotal": subtotal, "positions": len(items)})

    discount = 0
    if coupon == "SALE10":
        discount = subtotal * 10 // 100
        emit("M-APP", "APP.COUPON.APPLIED", "c-1", level="INFO", req=["REQ-0002"],
             detail={"coupon": "SALE10", "percent": 10, "discount": discount})
    else:
        emit("M-APP", "APP.COUPON.REJECTED", "c-1", level="INFO", req=["REQ-0002"],
             detail={"coupon": coupon, "discount": 0})
        if member:
            discount = subtotal * 5 // 100
            emit("M-APP", "APP.MEMBER.DISCOUNT", "c-1", level="INFO", req=["REQ-0003"],
                 detail={"member": True, "percent": 5, "discount": discount})

    after_discount = subtotal - discount
    shipping = 0 if after_discount >= 3000 else 300
    emit("M-APP", "APP.SHIPPING.COMPUTED", "c-1", level="INFO", req=["REQ-0004"],
         detail={"after_discount": after_discount, "shipping": shipping})

    total = subtotal - discount + shipping
    emit("M-APP", "APP.TOTAL.COMPUTED", "c-1", level="INFO", req=["REQ-0005"],
         detail={"subtotal": subtotal, "discount": discount,
                 "shipping": shipping, "total": total})
    return {"subtotal": subtotal, "discount": discount,
            "shipping": shipping, "total": total}
>>>

<<<FILE scenario.json
[
  {"items": [{"sku": "a", "price": 500, "qty": 2}], "coupon": "SALE10", "member": false},
  {"items": [{"sku": "a", "price": 500, "qty": 2}], "coupon": "NOPE", "member": false},
  {"items": [{"sku": "a", "price": 500, "qty": 2}], "coupon": null, "member": true},
  {"items": [{"sku": "a", "price": 500, "qty": 2}], "coupon": "SALE10", "member": true},
  {"items": [{"sku": "b", "price": 1600, "qty": 2}], "coupon": null, "member": false},
  {"items": [], "coupon": null, "member": false}
]
>>>

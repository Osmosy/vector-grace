<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 2478, "completion_tokens": 1272, "total_tokens": 3750, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 146}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0010077, "allowance": 0.0010077, "tokens": {"input": 2478, "output": 1272, "reasoning": 146, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
```src/app.py
from src.log import emit


def solve(data: dict) -> dict:
    items = data.get("items") or []
    coupon = data.get("coupon")
    member = bool(data.get("member"))

    subtotal = 0
    for it in items:
        amount = int(it["price"]) * int(it["qty"])
        subtotal += amount
        emit("M-APP", "APP.ITEM.LINE", "c1", level="INFO", req=["REQ-0001"],
             detail={"sku": it.get("sku"), "price": int(it["price"]),
                     "qty": int(it["qty"]), "amount": amount})

    emit("M-APP", "APP.CART.SUBTOTAL", "c1", level="INFO", req=["REQ-0001"],
         detail={"value": subtotal})

    discount = 0
    if coupon == "SALE10":
        discount = subtotal * 10 // 100
        emit("M-APP", "APP.COUPON.APPLIED", "c3", level="INFO", req=["REQ-0002"],
             detail={"coupon": "SALE10", "percent": 10})
        emit("M-APP", "APP.DISCOUNT.SET", "c3", level="INFO", req=["REQ-0002"],
             detail={"value": discount, "source": "coupon"})
    elif coupon is not None:
        emit("M-APP", "APP.COUPON.REJECTED", "c4", level="INFO", req=["REQ-0002"],
             detail={"coupon": coupon})
        emit("M-APP", "APP.DISCOUNT.SET", "c4", level="INFO", req=["REQ-0002"],
             detail={"value": 0, "source": "coupon"})
    elif member and subtotal > 0:
        discount = subtotal * 5 // 100
        emit("M-APP", "APP.MEMBER.DISCOUNT", "c6", level="INFO", req=["REQ-0003"],
             detail={"percent": 5})
        emit("M-APP", "APP.DISCOUNT.SET", "c6", level="INFO", req=["REQ-0003"],
             detail={"value": discount, "source": "member"})
    else:
        emit("M-APP", "APP.DISCOUNT.SET", "c8", level="INFO", req=["REQ-0002", "REQ-0003"],
             detail={"value": 0, "source": "none"})

    after_discount = subtotal - discount
    if len(items) == 0:
        shipping = 0
        emit("M-APP", "APP.SHIPPING.SET", "c11", level="INFO", req=["REQ-0004"],
             detail={"value": 0, "reason": "empty"})
    elif after_discount >= 3000:
        shipping = 0
        emit("M-APP", "APP.SHIPPING.SET", "c10", level="INFO", req=["REQ-0004"],
             detail={"value": 0, "reason": "free"})
    else:
        shipping = 300
        emit("M-APP", "APP.SHIPPING.SET", "c9", level="INFO", req=["REQ-0004"],
             detail={"value": 300, "reason": "standard"})

    total = subtotal - discount + shipping
    emit("M-APP", "APP.TOTAL", "c12", level="INFO", req=["REQ-0005"],
         detail={"value": total, "subtotal": subtotal,
                 "discount": discount, "shipping": shipping})

    return {"subtotal": subtotal, "discount": discount,
            "shipping": shipping, "total": total}
```

```scenario.json
[
  {"id": "s1", "data": {"items": [{"sku": "a", "price": 500, "qty": 2}], "coupon": "SALE10", "member": false}},
  {"id": "s2", "data": {"items": [{"sku": "b", "price": 100, "qty": 3}], "coupon": null, "member": true}},
  {"id": "s3", "data": {"items": [{"sku": "c", "price": 250, "qty": 1}], "coupon": null, "member": false}},
  {"id": "s4", "data": {"items": [{"sku": "d", "price": 50, "qty": 2}], "coupon": "MYSTERY", "member": true}},
  {"id": "s5", "data": {"items": [{"sku": "e", "price": 3500, "qty": 1}], "coupon": null, "member": false}},
  {"id": "s6", "data": {"items": [], "coupon": null, "member": false}},
  {"id": "s7", "data": {"items": [{"sku": "f", "price": 333, "qty": 1}], "coupon": "SALE10", "member": false}},
  {"id": "s8", "data": {"items": [{"sku": "g", "price": 999, "qty": 4}], "coupon": "SALE10", "member": true}}
]
```

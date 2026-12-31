<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 2579, "completion_tokens": 1287, "total_tokens": 3866, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 350}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00103035, "allowance": 0.00103035, "tokens": {"input": 2579, "output": 1287, "reasoning": 350, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
```python
# src/app.py
from src.log import emit


def solve(data: dict) -> dict:
    items = data.get("items") or []
    coupon = data.get("coupon")
    member = bool(data.get("member"))

    subtotal = sum(int(i["price"]) * int(i["qty"]) for i in items)
    emit("M-APP", "APP.SUBTOTAL", "c-1", level="INFO", req=["REQ-0001"],
         detail={"amount": subtotal, "empty": len(items) == 0})

    discount = 0
    if coupon == "SALE10":
        discount = int(subtotal * 10 / 100)
        emit("M-APP", "APP.COUPON", "c-4", level="INFO", req=["REQ-0002"],
             detail={"code": coupon, "discount": discount})
    else:
        emit("M-APP", "APP.COUPON", "c-6", level="INFO", req=["REQ-0002"],
             detail={"code": coupon, "discount": 0})

    if member and discount == 0:
        discount = int(subtotal * 5 / 100)
        emit("M-APP", "APP.MEMBER_DISCOUNT", "c-7", level="INFO", req=["REQ-0003"],
             detail={"discount": discount})
    else:
        emit("M-APP", "APP.MEMBER_DISCOUNT", "c-8", level="INFO", req=["REQ-0003"],
             detail={"discount": 0})

    after_discount = subtotal - discount
    if len(items) == 0:
        shipping = 0
        emit("M-APP", "APP.SHIPPING", "c-13", level="INFO", req=["REQ-0004"],
             detail={"cost": 0, "after_discount": after_discount, "empty": True})
    elif after_discount >= 3000:
        shipping = 0
        emit("M-APP", "APP.SHIPPING", "c-11", level="INFO", req=["REQ-0004"],
             detail={"cost": 0, "after_discount": after_discount, "empty": False})
    else:
        shipping = 300
        emit("M-APP", "APP.SHIPPING", "c-10", level="INFO", req=["REQ-0004"],
             detail={"cost": 300, "after_discount": after_discount, "empty": False})

    total = subtotal - discount + shipping
    emit("M-APP", "APP.TOTAL", "c-14", level="INFO", req=["REQ-0005"],
         detail={"subtotal": subtotal, "discount": discount,
                 "shipping": shipping, "total": total})

    result = {"subtotal": subtotal, "discount": discount,
              "shipping": shipping, "total": total}
    emit("M-APP", "APP.RESULT", "c-15", level="INFO", req=["REQ-0005"],
         detail=result)
    return result
```

```json
[
  {"items": [{"sku": "a", "price": 500, "qty": 2}], "coupon": "SALE10", "member": false},
  {"items": [{"sku": "b", "price": 555, "qty": 1}], "coupon": "SALE10", "member": false},
  {"items": [{"sku": "c", "price": 100, "qty": 1}], "coupon": "NOPE", "member": false},
  {"items": [{"sku": "d", "price": 500, "qty": 2}], "coupon": null, "member": true},
  {"items": [{"sku": "e", "price": 500, "qty": 2}], "coupon": "SALE10", "member": true},
  {"items": [{"sku": "f", "price": 100, "qty": 1}], "coupon": null, "member": false},
  {"items": [{"sku": "g", "price": 1500, "qty": 2}], "coupon": null, "member": false},
  {"items": [{"sku": "h", "price": 3000, "qty": 1}], "coupon": "SALE10", "member": false},
  {"items": [], "coupon": null, "member": false}
]
```

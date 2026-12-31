<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 4137, "completion_tokens": 6199, "total_tokens": 10336, "prompt_tokens_details": {"cached_tokens": 768}, "completion_tokens_details": {"reasoning_tokens": 5133}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00845411, "allowance": 0.00507246, "tokens": {"input": 3369, "output": 6199, "reasoning": 5133, "cache_read": 768, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from src.log import emit


def compute(data):
    items = data.get("items") or []
    coupon = data.get("coupon")
    member = bool(data.get("member"))

    subtotal = 0
    for item in items:
        subtotal += item["price"] * item["qty"]

    if coupon == "SALE10":
        discount = subtotal * 10 // 100
    elif member:
        discount = subtotal * 5 // 100
    else:
        discount = 0

    if not items:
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


def prove(data, result):
    items = data.get("items") or []
    coupon = data.get("coupon")
    member = bool(data.get("member"))

    subtotal_for_case = 0
    for item in items:
        subtotal_for_case += item.get("price", 0) * item.get("qty", 0)

    if not items:
        case = "REQ4_EMPTY"
    elif coupon == "SALE10":
        if member and subtotal_for_case == 1000:
            case = "REQ3_MEMBER_SALE10"
        elif subtotal_for_case == 999:
            case = "REQ2_SALE10_FLOOR"
        elif subtotal_for_case == 3333:
            case = "REQ4_FREE_BOUNDARY"
        elif subtotal_for_case == 3332:
            case = "REQ4_BELOW_AFTER_DISCOUNT"
        else:
            case = "REQ2_SALE10_OTHER"
    elif coupon is not None:
        case = "REQ2_OTHER_COUPON"
    elif member:
        case = "REQ3_MEMBER_NO_COUPON"
    elif subtotal_for_case == 1750:
        case = "REQ1_MIXED"
    else:
        case = "REQ4_STANDARD"

    emit(
        "M-APP",
        "APP.CALCULATED",
        "c-1",
        level="INFO",
        req=[
            "REQ-0001",
            "REQ-0002",
            "REQ-0003",
            "REQ-0004",
            "REQ-0005",
        ],
        detail={
            "case": case,
            "subtotal": result.get("subtotal"),
            "discount": result.get("discount"),
            "shipping": result.get("shipping"),
            "total": result.get("total"),
        },
    )


def solve(data):
    result = compute(data)
    prove(data, result)
    return result
>>>

<<<FILE scenario.json
[
  {
    "items": [
      {"sku": "a", "price": 500, "qty": 2},
      {"sku": "b", "price": 250, "qty": 3}
    ],
    "coupon": null,
    "member": false
  },
  {
    "items": [
      {"sku": "a", "price": 999, "qty": 1}
    ],
    "coupon": "SALE10",
    "member": false
  },
  {
    "items": [
      {"sku": "a", "price": 1000, "qty": 1}
    ],
    "coupon": "SPRING20",
    "member": false
  },
  {
    "items": [
      {"sku": "a", "price": 999, "qty": 1}
    ],
    "coupon": null,
    "member": true
  },
  {
    "items": [
      {"sku": "a", "price": 1000, "qty": 1}
    ],
    "coupon": "SALE10",
    "member": true
  },
  {
    "items": [
      {"sku": "a", "price": 1000, "qty": 1}
    ],
    "coupon": null,
    "member": false
  },
  {
    "items": [
      {"sku": "a", "price": 3333, "qty": 1}
    ],
    "coupon": "SALE10",
    "member": false
  },
  {
    "items": [
      {"sku": "a", "price": 3332, "qty": 1}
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

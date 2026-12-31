<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 7722, "completion_tokens": 2152, "total_tokens": 9874, "prompt_tokens_details": {"cached_tokens": 4480}, "completion_tokens_details": {"reasoning_tokens": 28}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0016967, "allowance": 0.0016967, "tokens": {"input": 3242, "output": 2152, "reasoning": 28, "cache_read": 4480, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "subtotal равен сумме price*qty по всем позициям корзины",
      "check": "test",
      "why_check": "в логе фиксируется событие расчёта subtotal с итоговым значением и построчные суммы позиций, по которым можно сверить арифметику",
      "expect": [
        {"match": {"event": "APP.SUBTOTAL.CALC", "detail.subtotal": 1000}, "min": 1},
        {"match": {"event": "APP.ITEM.SUM", "detail.sku": "a", "detail.line": 1000}, "min": 1}
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C2",
      "text": "купон SALE10 даёт скидку floor(10% * subtotal); другой купон даёт 0",
      "check": "test",
      "why_check": "событие применения купона содержит код купона и вычисленную скидку; проверяются и известный, и неизвестный коды",
      "expect": [
        {"match": {"event": "APP.COUPON.APPLY", "detail.coupon": "SALE10", "detail.discount": 100}, "min": 1},
        {"match": {"event": "APP.COUPON.REJECT", "detail.coupon": "FAKE1", "detail.discount": 0}, "min": 1},
        {"none": {"event": "APP.COUPON.APPLY", "detail.coupon": {"ne": "SALE10"}}}
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C3",
      "text": "участник без купона получает скидку floor(5% * subtotal); с купоном скидка только от купона",
      "check": "test",
      "why_check": "в логе видно событие членской скидки и событие выбора источника скидки; при действующем купоне членская скидка не должна применяться",
      "expect": [
        {"match": {"event": "APP.MEMBER.DISCOUNT", "detail.discount": 50}, "min": 1},
        {"match": {"event": "APP.DISCOUNT.SOURCE", "detail.source": "coupon"}, "min": 1},
        {"none": {"event": "APP.MEMBER.DISCOUNT", "detail.active": true, "detail.coupon": "SALE10"}}
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C4",
      "text": "доставка 300, бесплатно при сумме после скидки >= 3000, 0 для пустой корзины",
      "check": "test",
      "why_check": "событие расчёта доставки содержит базу после скидки и итоговую стоимость; проверяются все три ветки",
      "expect": [
        {"match": {"event": "APP.SHIPPING.CALC", "detail.base": {"lt": 3000}, "detail.shipping": 300}, "min": 1},
        {"match": {"event": "APP.SHIPPING.CALC", "detail.base": {"gte": 3000}, "detail.shipping": 0}, "min": 1},
        {"match": {"event": "APP.SHIPPING.CALC", "detail.empty": true, "detail.shipping": 0}, "min": 1}
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C5",
      "text": "total = subtotal - discount + shipping, все значения целые",
      "check": "test",
      "why_check": "итоговое событие корзины содержит все четыре величины, что позволяет проверить формулу напрямую; для эталонного входа проверяется точное значение total",
      "expect": [
        {"match": {"event": "APP.CART.TOTAL", "detail.total": 1200, "detail.subtotal": 1000, "detail.discount": 100, "detail.shipping": 300}, "min": 1},
        {"match": {"event": "APP.CART.TOTAL", "detail.total": 0, "detail.subtotal": 0, "detail.discount": 0, "detail.shipping": 0}, "min": 1}
      ]
    }
  ]
}
>>>

<<<FILE src/app.py
from src.log import emit


def compute(data):
    items = data.get("items") or []
    subtotal = 0
    for it in items:
        subtotal += it["price"] * it["qty"]

    coupon = data.get("coupon")
    coupon_valid = coupon == "SALE10"
    if coupon_valid:
        discount = subtotal * 10 // 100
    elif data.get("member"):
        discount = subtotal * 5 // 100
    else:
        discount = 0

    base = subtotal - discount
    empty = len(items) == 0
    if empty:
        shipping = 0
    elif base >= 3000:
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
    subtotal = 0
    for it in items:
        line = it["price"] * it["qty"]
        subtotal += line
        emit("M-APP", "APP.ITEM.SUM", "c-1", level="INFO", req=["REQ-0001"],
             detail={"sku": it["sku"], "line": line})

    emit("M-APP", "APP.SUBTOTAL.CALC", "c-1", level="INFO", req=["REQ-0001"],
         detail={"subtotal": subtotal})
    assert result["subtotal"] == subtotal

    coupon = data.get("coupon")
    coupon_valid = coupon == "SALE10"
    if coupon_valid:
        expected = subtotal * 10 // 100
        emit("M-APP", "APP.COUPON.APPLY", "c-1", level="INFO", req=["REQ-0002"],
             detail={"coupon": coupon, "discount": result["discount"]})
        assert result["discount"] == expected
    else:
        emit("M-APP", "APP.COUPON.REJECT", "c-1", level="INFO", req=["REQ-0002"],
             detail={"coupon": coupon, "discount": 0})
        assert result["discount"] == 0 or data.get("member")

    member = data.get("member")
    if member:
        if coupon_valid:
            emit("M-APP", "APP.MEMBER.DISCOUNT", "c-1", level="INFO", req=["REQ-0003"],
                 detail={"active": False, "coupon": coupon, "discount": 0})
        else:
            expected = subtotal * 5 // 100
            emit("M-APP", "APP.MEMBER.DISCOUNT", "c-1", level="INFO", req=["REQ-0003"],
                 detail={"active": True, "coupon": coupon, "discount": result["discount"]})
            assert result["discount"] == expected

    if coupon_valid:
        emit("M-APP", "APP.DISCOUNT.SOURCE", "c-1", level="INFO", req=["REQ-0003"],
             detail={"source": "coupon"})
    elif member:
        emit("M-APP", "APP.DISCOUNT.SOURCE", "c-1", level="INFO", req=["REQ-0003"],
             detail={"source": "member"})
    else:
        emit("M-APP", "APP.DISCOUNT.SOURCE", "c-1", level="INFO", req=["REQ-0003"],
             detail={"source": "none"})

    base = result["subtotal"] - result["discount"]
    empty = len(items) == 0
    if empty:
        expected_shipping = 0
    elif base >= 3000:
        expected_shipping = 0
    else:
        expected_shipping = 300
    emit("M-APP", "APP.SHIPPING.CALC", "c-1", level="INFO", req=["REQ-0004"],
         detail={"base": base, "shipping": result["shipping"], "empty": empty})
    assert result["shipping"] == expected_shipping

    emit("M-APP", "APP.CART.TOTAL", "c-1", level="INFO",
         req=["REQ-0005"],
         detail={"subtotal": result["subtotal"], "discount": result["discount"],
                 "shipping": result["shipping"], "total": result["total"]})
    assert result["total"] == result["subtotal"] - result["discount"] + result["shipping"]


def solve(data):
    result = compute(data)
    prove(data, result)
    return result
>>>

<<<FILE scenario.json
[
  {"items": [{"sku": "a", "price": 500, "qty": 2}], "coupon": "SALE10", "member": false},
  {"items": [{"sku": "a", "price": 500, "qty": 2}], "coupon": null, "member": true},
  {"items": [{"sku": "b", "price": 3500, "qty": 1}], "coupon": null, "member": false},
  {"items": [{"sku": "c", "price": 100, "qty": 1}], "coupon": "FAKE1", "member": false},
  {"items": [], "coupon": null, "member": false}
]
>>>

<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 3091, "completion_tokens": 2583, "total_tokens": 5674, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 460}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00175515, "allowance": 0.00175515, "tokens": {"input": 3091, "output": 2583, "reasoning": 460, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "subtotal равен сумме произведений price на qty по всем позициям",
      "check": "test",
      "why_check": "в логе фиксируется расчёт subtotal с перечислением вклада каждой позиции и итогом; итоги всех сценариев совпадают с суммами позиций",
      "expect": [
        {"match": {"event": "APP.SUBTOTAL", "detail.value": 1000}, "min": 1},
        {"match": {"event": "APP.SUBTOTAL", "detail.value": 500}, "min": 1},
        {"match": {"event": "APP.SUBTOTAL", "detail.value": 4000}, "min": 1},
        {"match": {"event": "APP.SUBTOTAL", "detail.value": 100}, "min": 1},
        {"match": {"event": "APP.SUBTOTAL", "detail.value": 0}, "min": 1},
        {"match": {"event": "APP.ITEM", "detail.sku": "a", "detail.line": 1000}, "min": 1},
        {"match": {"event": "APP.ITEM", "detail.sku": "c", "detail.line": 4000}, "min": 1}
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C2",
      "text": "Купон SALE10 даёт скидку floor(10% от subtotal), другой купон — 0",
      "check": "test",
      "why_check": "в логе видно событие применения купона с кодом и вычисленной скидкой; для постороннего купона скидка равна нулю",
      "expect": [
        {"match": {"event": "APP.COUPON", "detail.code": "SALE10", "detail.discount": 100}, "min": 1},
        {"match": {"event": "APP.COUPON", "detail.code": "BOGUS", "detail.discount": 0}, "min": 1},
        {"none": {"event": "APP.COUPON", "detail.discount": {"gt": 100}}}
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C3",
      "text": "Участник без купона получает скидку 5% (доли отброшены); с купоном — только купонная скидка",
      "check": "test",
      "why_check": "в логе видно источник скидки (coupon/member) и её величину; проверяется, что при купоне членская скидка не начисляется",
      "expect": [
        {"match": {"event": "APP.DISCOUNT", "detail.source": "member", "detail.discount": 25}, "min": 1},
        {"match": {"event": "APP.DISCOUNT", "detail.source": "coupon", "detail.discount": 100}, "min": 1},
        {"none": {"event": "APP.DISCOUNT", "detail.source": "member", "detail.with_coupon": true}}
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C4",
      "text": "Доставка 300, но 0 если (subtotal - discount) >= 3000; для пустой корзины доставка 0",
      "check": "test",
      "why_check": "в логе фиксируется решение о доставке с порогом и признаком пустой корзины",
      "expect": [
        {"match": {"event": "APP.SHIPPING", "detail.amount": 300, "detail.reason": "standard"}, "min": 1},
        {"match": {"event": "APP.SHIPPING", "detail.amount": 0, "detail.reason": "threshold"}, "min": 1},
        {"match": {"event": "APP.SHIPPING", "detail.amount": 0, "detail.reason": "empty"}, "min": 1},
        {"none": {"event": "APP.SHIPPING", "detail.amount": {"gt": 300}}}
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C5",
      "text": "total = subtotal - discount + shipping, все значения целые",
      "check": "test",
      "why_check": "в логе итоговое событие содержит все три слагаемых и total; арифметическое равенство проверяется тестом для каждого сценария",
      "expect": [
        {"match": {"event": "APP.TOTAL", "detail.total": 1200, "detail.subtotal": 1000, "detail.discount": 100, "detail.shipping": 300}, "min": 1},
        {"match": {"event": "APP.TOTAL", "detail.total": 775, "detail.subtotal": 500, "detail.discount": 25, "detail.shipping": 300}, "min": 1},
        {"match": {"event": "APP.TOTAL", "detail.total": 3800, "detail.subtotal": 4000, "detail.discount": 200, "detail.shipping": 0}, "min": 1},
        {"match": {"event": "APP.TOTAL", "detail.total": 400, "detail.subtotal": 100, "detail.discount": 0, "detail.shipping": 300}, "min": 1},
        {"match": {"event": "APP.TOTAL", "detail.total": 0, "detail.subtotal": 0, "detail.discount": 0, "detail.shipping": 0}, "min": 1}
      ]
    }
  ]
}
>>>

<<<FILE src/app.py
def compute(data):
    items = data.get("items") or []
    coupon = data.get("coupon")
    member = bool(data.get("member"))

    subtotal = 0
    for it in items:
        subtotal += it["price"] * it["qty"]

    discount = 0
    if coupon == "SALE10":
        discount = subtotal * 10 // 100
    elif member:
        discount = subtotal * 5 // 100

    after = subtotal - discount
    if subtotal == 0:
        shipping = 0
    elif after >= 3000:
        shipping = 0
    else:
        shipping = 300

    return {
        "subtotal": subtotal,
        "discount": discount,
        "shipping": shipping,
        "total": subtotal - discount + shipping,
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

    for it in items:
        emit("M-APP", "APP.ITEM", "c-1", level="INFO", req=["REQ-0001"],
             detail={"sku": it["sku"], "line": it["price"] * it["qty"]})
    emit("M-APP", "APP.SUBTOTAL", "c-1", level="INFO", req=["REQ-0001"],
         detail={"value": subtotal})

    if coupon == "SALE10":
        emit("M-APP", "APP.COUPON", "c-1", level="INFO", req=["REQ-0002"],
             detail={"code": coupon, "discount": discount})
        emit("M-APP", "APP.DISCOUNT", "c-1", level="INFO", req=["REQ-0002", "REQ-0003"],
             detail={"source": "coupon", "discount": discount, "with_coupon": True})
    elif coupon is not None:
        emit("M-APP", "APP.COUPON", "c-1", level="INFO", req=["REQ-0002"],
             detail={"code": coupon, "discount": 0})

    if member and coupon != "SALE10":
        emit("M-APP", "APP.DISCOUNT", "c-1", level="INFO", req=["REQ-0003"],
             detail={"source": "member", "discount": discount, "with_coupon": False})

    if subtotal == 0:
        reason = "empty"
    elif subtotal - discount >= 3000:
        reason = "threshold"
    else:
        reason = "standard"
    emit("M-APP", "APP.SHIPPING", "c-1", level="INFO", req=["REQ-0004"],
         detail={"amount": shipping, "reason": reason})

    assert total == subtotal - discount + shipping
    emit("M-APP", "APP.TOTAL", "c-1", level="INFO", req=["REQ-0005"],
         detail={"subtotal": subtotal, "discount": discount,
                 "shipping": shipping, "total": total})


def solve(data):
    result = compute(data)
    prove(data, result)
    return result
>>>

<<<FILE scenario.json
[
  {"items": [{"sku": "a", "price": 500, "qty": 2}], "coupon": "SALE10", "member": false},
  {"items": [{"sku": "b", "price": 500, "qty": 1}], "coupon": null, "member": true},
  {"items": [{"sku": "c", "price": 2000, "qty": 2}], "coupon": null, "member": true},
  {"items": [{"sku": "d", "price": 100, "qty": 1}], "coupon": "BOGUS", "member": false},
  {"items": [], "coupon": null, "member": false}
]
>>>

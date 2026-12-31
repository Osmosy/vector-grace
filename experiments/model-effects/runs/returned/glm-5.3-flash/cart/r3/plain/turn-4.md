<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 5832, "completion_tokens": 3326, "total_tokens": 9158, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 1001}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0025378, "allowance": 0.0025378, "tokens": {"input": 5832, "output": 3326, "reasoning": 1001, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "subtotal равен сумме price*qty по всем позициям корзины",
      "check": "test",
      "why_check": "в логе фиксируется событие расчёта subtotal с итоговой суммой и числом позиций; для 1 позиции 500*2 ожидается 1000, для корзины из двух позиций 1600+1600 ожидается 3200",
      "expect": [
        {"match": {"event": "APP.SUBTOTAL.COMPUTED", "detail.positions": 1, "detail.subtotal": 1000}, "min": 1},
        {"match": {"event": "APP.SUBTOTAL.COMPUTED", "detail.positions": 2, "detail.subtotal": 3200}, "min": 1}
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C2",
      "text": "купон SALE10 даёт скидку 10% от subtotal с отбрасыванием доли рубля",
      "check": "test",
      "why_check": "событие применения купона содержит код купона, процент и вычисленную скидку; для subtotal=1000 ожидается ровно 100",
      "expect": [
        {"match": {"event": "APP.COUPON.APPLIED", "detail.coupon": "SALE10"}, "min": 1},
        {"match": {"event": "APP.COUPON.APPLIED", "detail.percent": 10}, "min": 1},
        {"match": {"event": "APP.COUPON.APPLIED", "detail.discount": 100}, "min": 1}
      ]
    },
    {
      "id": "C3",
      "text": "любой другой купон не даёт скидки",
      "check": "test",
      "why_check": "событие отклонённого купона фиксирует код и нулевую скидку; применяется только SALE10 — ни одна запись применения не относится к другому купону",
      "expect": [
        {"match": {"event": "APP.COUPON.REJECTED", "detail.coupon": "NOPE", "detail.discount": 0}, "min": 1},
        {"none": {"event": "APP.COUPON.APPLIED", "detail.coupon": {"ne": "SALE10"}}}
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C4",
      "text": "участник клуба без купона получает скидку 5% с отбрасыванием доли рубля",
      "check": "test",
      "why_check": "событие членской скидки содержит флаг member и вычисленную скидку; для subtotal=1000 ожидается ровно 50; применяется только купон SALE10, поэтому членская скидка не смешивается с чужим купоном",
      "expect": [
        {"match": {"event": "APP.MEMBER.DISCOUNT", "detail.member": true}, "min": 1},
        {"match": {"event": "APP.MEMBER.DISCOUNT", "detail.percent": 5}, "min": 1},
        {"match": {"event": "APP.MEMBER.DISCOUNT", "detail.discount": 50}, "min": 1},
        {"none": {"event": "APP.COUPON.APPLIED", "detail.coupon": {"ne": "SALE10"}}}
      ]
    },
    {
      "id": "C5",
      "text": "скидки не складываются: при действующем купоне членская скидка не применяется",
      "check": "test",
      "why_check": "событие применения купона содержит флаг member и поле member_discount; для входа с купоном SALE10 и member=true видно применение купона с нулевой членской скидкой",
      "expect": [
        {"match": {"event": "APP.COUPON.APPLIED", "detail.coupon": "SALE10", "detail.member": true, "detail.member_discount": 0}, "min": 1}
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C6",
      "text": "доставка 300, если после скидки меньше 3000",
      "check": "test",
      "why_check": "событие расчёта доставки содержит сумму после скидки и стоимость доставки",
      "expect": [
        {"match": {"event": "APP.SHIPPING.COMPUTED", "detail.shipping": 300}, "min": 1},
        {"match": {"event": "APP.SHIPPING.COMPUTED", "detail.after_discount": {"lt": 3000}}, "min": 1}
      ]
    },
    {
      "id": "C7",
      "text": "при сумме после скидки 3000 и более доставка 0",
      "check": "test",
      "why_check": "событие расчёта доставки с after_discount>=3000 и shipping=0",
      "expect": [
        {"match": {"event": "APP.SHIPPING.COMPUTED", "detail.after_discount": {"gte": 3000}, "detail.shipping": 0}, "min": 1}
      ]
    },
    {
      "id": "C8",
      "text": "за пустую корзину доставку не берут",
      "check": "test",
      "why_check": "для пустой корзины видно событие пустой корзины и событие доставки с нулём",
      "expect": [
        {"match": {"event": "APP.CART.EMPTY"}, "min": 1},
        {"match": {"event": "APP.SHIPPING.COMPUTED", "detail.shipping": 0}, "min": 1}
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C9",
      "text": "total равен subtotal минус discount плюс shipping",
      "check": "test",
      "why_check": "событие итога содержит все три слагаемых и результат; для примера 1000-100+300 ожидается ровно 1200",
      "expect": [
        {"match": {"event": "APP.TOTAL.COMPUTED", "detail.subtotal": 1000, "detail.discount": 100, "detail.shipping": 300, "detail.total": 1200}, "min": 1}
      ]
    }
  ]
}
>>>

<<<FILE src/app.py
from src.log import emit


def solve(data: dict) -> dict:
    items = data.get("items") or []
    coupon = data.get("coupon")
    member = bool(data.get("member"))

    if not items:
        emit("M-APP", "APP.CART.EMPTY", "c-1", level="INFO", req=["REQ-0004"],
             detail={})
        emit("M-APP", "APP.SHIPPING.COMPUTED", "c-1", level="INFO", req=["REQ-0004"],
             detail={"after_discount": 0, "shipping": 0})
        emit("M-APP", "APP.TOTAL.COMPUTED", "c-1", level="INFO", req=["REQ-0005"],
             detail={"subtotal": 0, "discount": 0, "shipping": 0, "total": 0})
        return {"subtotal": 0, "discount": 0, "shipping": 0, "total": 0}

    subtotal = 0
    for i in items:
        subtotal += int(i["price"]) * int(i["qty"])
    emit("M-APP", "APP.SUBTOTAL.COMPUTED", "c-1", level="INFO", req=["REQ-0001"],
         detail={"subtotal": subtotal, "positions": len(items)})

    discount = 0
    if coupon == "SALE10":
        discount = subtotal * 10 // 100
        emit("M-APP", "APP.COUPON.APPLIED", "c-1", level="INFO",
             req=["REQ-0002", "REQ-0003"],
             detail={"coupon": "SALE10", "percent": 10, "discount": discount,
                     "member": member, "member_discount": 0})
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
  {"items": [{"sku": "b", "price": 1600, "qty": 1}, {"sku": "c", "price": 1600, "qty": 1}], "coupon": null, "member": false},
  {"items": [{"sku": "d", "price": 1600, "qty": 2}], "coupon": null, "member": false},
  {"items": [], "coupon": null, "member": false}
]
>>>

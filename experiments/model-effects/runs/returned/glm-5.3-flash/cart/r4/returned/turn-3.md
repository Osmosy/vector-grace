<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 3861, "completion_tokens": 2987, "total_tokens": 6848, "prompt_tokens_details": {"cached_tokens": 2240}, "completion_tokens_details": {"reasoning_tokens": 392}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00180385, "allowance": 0.00180385, "tokens": {"input": 1621, "output": 2987, "reasoning": 392, "cache_read": 2240, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "subtotal равен сумме price*qty по всем позициям",
      "check": "test",
      "why_check": "в логе видны строки корзины с price*qty и итоговая запись subtotal; сверка значений доказывает формулу",
      "expect": [
        {"match": {"event": "APP.CART.LINE", "detail.sku": "a", "detail.line_sum": 1000}, "min": 1},
        {"match": {"event": "APP.SUBTOTAL", "detail.subtotal": 1000}, "min": 1}
      ]
    },
    {
      "id": "C2",
      "text": "subtotal учитывает количество каждой позиции",
      "check": "test",
      "why_check": "запись строки корзины содержит qty и line_sum=price*qty, что видно в логе",
      "expect": [
        {"match": {"event": "APP.CART.LINE", "detail.qty": 2, "detail.line_sum": {"eq": 1000}}, "min": 1}
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "купон SALE10 даёт скидку floor(10% от subtotal)",
      "check": "test",
      "why_check": "в логе видна применённая скидка купона; для subtotal=1000 это ровно 100",
      "expect": [
        {"match": {"event": "APP.COUPON.APPLIED", "detail.coupon": "SALE10", "detail.discount": 100}, "min": 1}
      ]
    },
    {
      "id": "C4",
      "text": "неизвестный купон не даёт скидки",
      "check": "test",
      "why_check": "в логе видна запись об отклонённом купоне и итог с нулевой скидкой при этом купоне",
      "expect": [
        {"match": {"event": "APP.COUPON.REJECTED", "detail.coupon": "BOGUS"}, "min": 1},
        {"match": {"event": "APP.TOTAL", "detail.discount": 0, "detail.has_coupon_discount": false}, "min": 1}
      ]
    },
    {
      "id": "C5",
      "text": "доли рубля при скидке купона отбрасываются",
      "check": "test",
      "why_check": "при subtotal=999 скидка должна быть floor(99.9)=99; в логе видно точное значение discount",
      "expect": [
        {"match": {"event": "APP.COUPON.APPLIED", "detail.coupon": "SALE10", "detail.subtotal": 999, "detail.discount": 99}, "min": 1}
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C6",
      "text": "участник клуба без купона получает скидку floor(5% от subtotal)",
      "check": "test",
      "why_check": "в логе видна членская скидка; для subtotal=1000 это 50",
      "expect": [
        {"match": {"event": "APP.MEMBER.DISCOUNT", "detail.discount": 50}, "min": 1}
      ]
    },
    {
      "id": "C7",
      "text": "скидки не складываются: с действующим купоном членская скидка не применяется",
      "check": "test",
      "why_check": "в итоговой записи для входа с купоном и членством видно, что применён только купон, а членской скидки нет",
      "expect": [
        {"match": {"event": "APP.TOTAL", "detail.has_coupon_discount": true, "detail.has_member_discount": false, "detail.discount": 100}, "min": 1}
      ]
    },
    {
      "id": "C8",
      "text": "не-участник без купона не получает никакой скидки",
      "check": "test",
      "why_check": "в итоговой записи для такого входа обе метки скидок ложны и discount равен 0",
      "expect": [
        {"match": {"event": "APP.TOTAL", "detail.has_coupon_discount": false, "detail.has_member_discount": false, "detail.discount": 0}, "min": 1}
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C9",
      "text": "доставка стоит 300, если после скидки меньше 3000",
      "check": "test",
      "why_check": "в логе видна запись доставки 300 при after_discount < 3000",
      "expect": [
        {"match": {"event": "APP.SHIPPING", "detail.shipping": 300, "detail.after_discount": {"lt": 3000}}, "min": 1}
      ]
    },
    {
      "id": "C10",
      "text": "при сумме после скидки >= 3000 доставка бесплатна",
      "check": "test",
      "why_check": "в логе видна доставка 0 при after_discount >= 3000",
      "expect": [
        {"match": {"event": "APP.SHIPPING", "detail.shipping": 0, "detail.after_discount": {"gte": 3000}}, "min": 1}
      ]
    },
    {
      "id": "C11",
      "text": "пустая корзина — доставка не берётся",
      "check": "test",
      "why_check": "в итоговой записи для пустой корзины видно empty_cart=true и shipping=0",
      "expect": [
        {"match": {"event": "APP.TOTAL", "detail.empty_cart": true, "detail.shipping": 0, "detail.total": 0}, "min": 1}
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C12",
      "text": "total = subtotal - discount + shipping",
      "check": "test",
      "why_check": "в логе итоговая запись содержит все три компонента; их арифметическая связь проверяется по значениям",
      "expect": [
        {"match": {"event": "APP.TOTAL", "detail.subtotal": 1000, "detail.discount": 100, "detail.shipping": 300, "detail.total": 1200}, "min": 1}
      ]
    },
    {
      "id": "C13",
      "text": "total всегда целое число рублей",
      "check": "test",
      "why_check": "в итоговых записях поле total — целое значение; все сценарии дают целые итоги, что видно в логе",
      "expect": [
        {"match": {"event": "APP.TOTAL", "detail.total": 1200}, "min": 1},
        {"match": {"event": "APP.TOTAL", "detail.total": 0}, "min": 1},
        {"match": {"event": "APP.TOTAL", "detail.total": 5300}, "min": 1}
      ]
    }
  ]
}
>>>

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

    for i in items:
        emit("M-APP", "APP.CART.LINE", "c-1", level="INFO", req=["REQ-0001"],
             detail={"sku": i["sku"], "price": int(i["price"]),
                     "qty": int(i["qty"]),
                     "line_sum": int(i["price"]) * int(i["qty"])})

    emit("M-APP", "APP.SUBTOTAL", "c-1", level="INFO", req=["REQ-0001"],
         detail={"subtotal": result["subtotal"]})

    has_coupon = coupon is not None and coupon in _COUPONS
    has_member_discount = not has_coupon and member and result["subtotal"] > 0

    if coupon is not None and has_coupon:
        emit("M-APP", "APP.COUPON.APPLIED", "c-1", level="INFO", req=["REQ-0002"],
             detail={"coupon": coupon, "subtotal": result["subtotal"],
                     "discount": result["discount"]})
    elif coupon is not None:
        emit("M-APP", "APP.COUPON.REJECTED", "c-1", level="INFO", req=["REQ-0002"],
             detail={"coupon": coupon})
    if has_member_discount:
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
                 "empty_cart": empty,
                 "has_coupon_discount": has_coupon,
                 "has_member_discount": has_member_discount})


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

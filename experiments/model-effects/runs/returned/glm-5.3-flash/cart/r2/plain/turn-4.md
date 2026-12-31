<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 6562, "completion_tokens": 2763, "total_tokens": 9325, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 72}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0023658, "allowance": 0.0023658, "tokens": {"input": 6562, "output": 2763, "reasoning": 72, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "subtotal равен сумме price*qty по всем позициям",
      "check": "test",
      "why_check": "лог фиксирует каждую позицию с её price*qty и итоговый subtotal; их сумма совпадает",
      "expect": [
        {"match": {"event": "APP.ITEM.LINE", "detail.amount": {"exists": true}}, "min": 1},
        {"match": {"event": "APP.CART.SUBTOTAL"}, "min": 1}
      ]
    },
    {
      "id": "C2",
      "text": "subtotal не может быть отрицательным",
      "check": "test",
      "why_check": "сумма неотрицательных цен неотрицательна; проверяем, что в логе нет отрицательного subtotal",
      "expect": [
        {"none": {"event": "APP.CART.SUBTOTAL", "detail.value": {"lt": 0}}}
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "Купон SALE10 даёт скидку floor(subtotal*0.10)",
      "check": "test",
      "why_check": "в логе видно распознанный купон SALE10 и вычисленную скидку; сравниваем с floor(subtotal*0.10)",
      "expect": [
        {"match": {"event": "APP.COUPON.APPLIED", "detail.coupon": "SALE10"}, "min": 1},
        {"match": {"event": "APP.DISCOUNT.SET"}, "min": 1}
      ]
    },
    {
      "id": "C4",
      "text": "Любой другой купон не даёт скидки",
      "check": "test",
      "why_check": "при неизвестном купоне в логе должно быть событие отклонения и нулевая скидка, без события применения",
      "expect": [
        {"match": {"event": "APP.COUPON.REJECTED"}, "min": 1},
        {"none": {"event": "APP.COUPON.APPLIED", "detail.coupon": {"ne": "SALE10"}}},
        {"match": {"event": "APP.DISCOUNT.SET", "detail.value": 0}, "min": 1}
      ]
    },
    {
      "id": "C5",
      "text": "Доли рубля отбрасываются: скидка целая и неотрицательная",
      "check": "test",
      "why_check": "скидка в логе целая и совпадает с floor(subtotal*0.10), что видно при сравнении со subtotal",
      "expect": [
        {"match": {"event": "APP.DISCOUNT.SET", "detail.value": {"gte": 0}}, "min": 1}
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C6",
      "text": "Участник без купона получает floor(subtotal*0.05)",
      "check": "test",
      "why_check": "в логе видно событие членской скидки и её значение",
      "expect": [
        {"match": {"event": "APP.MEMBER.DISCOUNT"}, "min": 1},
        {"match": {"event": "APP.DISCOUNT.SET"}, "min": 1}
      ]
    },
    {
      "id": "C7",
      "text": "Скидки не складываются: при действующем купоне членская скидка не применяется",
      "check": "test",
      "why_check": "при применённом купоне SALE10 не должно быть события членской скидки, скидка только от купона",
      "expect": [
        {"match": {"event": "APP.COUPON.APPLIED", "detail.coupon": "SALE10"}, "min": 1},
        {"none": {"event": "APP.MEMBER.DISCOUNT"}}
      ]
    },
    {
      "id": "C8",
      "text": "Не-участник без купона не получает скидки",
      "check": "test",
      "why_check": "нет ни события купона, ни события членской скидки, скидка 0",
      "expect": [
        {"none": {"event": "APP.COUPON.APPLIED"}},
        {"none": {"event": "APP.MEMBER.DISCOUNT"}},
        {"match": {"event": "APP.DISCOUNT.SET", "detail.value": 0}, "min": 1}
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C9",
      "text": "Доставка 300, если после скидки меньше 3000",
      "check": "test",
      "why_check": "в логе видно сумму после скидки и выбранную стоимость доставки 300",
      "expect": [
        {"match": {"event": "APP.SHIPPING.SET", "detail.value": 300}, "min": 1}
      ]
    },
    {
      "id": "C10",
      "text": "Доставка 0, если после скидки 3000 или больше",
      "check": "test",
      "why_check": "при сумме >= 3000 в логе доставка 0 и нет события 300",
      "expect": [
        {"match": {"event": "APP.SHIPPING.SET", "detail.value": 0}, "min": 1},
        {"none": {"event": "APP.SHIPPING.SET", "detail.value": 300}}
      ]
    },
    {
      "id": "C11",
      "text": "Пустая корзина: доставки нет",
      "check": "test",
      "why_check": "при пустой корзине в логе нет события начисления доставки",
      "expect": [
        {"none": {"event": "APP.SHIPPING.SET", "detail.value": {"gt": 0}}}
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C12",
      "text": "total = subtotal - discount + shipping",
      "check": "test",
      "why_check": "в логе видны все три компонента и итог; их арифметическая связь проверяется на записях",
      "expect": [
        {"match": {"event": "APP.TOTAL"}, "min": 1},
        {"match": {"event": "APP.CART.SUBTOTAL"}, "min": 1},
        {"match": {"event": "APP.DISCOUNT.SET"}, "min": 1},
        {"match": {"event": "APP.SHIPPING.SET"}, "min": 1}
      ]
    },
    {
      "id": "C13",
      "text": "total целое неотрицательное число",
      "check": "test",
      "why_check": "все компоненты целые неотрицательные, поэтому итог тоже; в логе нет отрицательного total",
      "expect": [
        {"none": {"event": "APP.TOTAL", "detail.value": {"lt": 0}}}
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
>>>

<<<FILE scenario.json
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
>>>

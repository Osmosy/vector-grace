<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 3774, "completion_tokens": 2788, "total_tokens": 6562, "prompt_tokens_details": {"cached_tokens": 2240}, "completion_tokens_details": {"reasoning_tokens": 6}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0016913, "allowance": 0.0016913, "tokens": {"input": 1534, "output": 2788, "reasoning": 6, "cache_read": 2240, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "subtotal равен сумме price*qty по всем позициям корзины",
      "check": "test",
      "why_check": "функция логирует событие APP.SUBTOTAL с вычисленной суммой; тест с несколькими позициями и qty>1 проверяет, что сумма совпадает с суммой price*qty",
      "expect": [
        {"match": {"event": "APP.SUBTOTAL", "detail.subtotal": {"exists": true}, "detail.items_count": {"gte": 1}}, "min": 1}
      ]
    },
    {
      "id": "C2",
      "text": "количество (qty) учитывается в subtotal",
      "check": "test",
      "why_check": "в тесте example позиция с qty=2 и price=500; в логе subtotal должен быть 1000, а не 500",
      "expect": [
        {"match": {"event": "APP.SUBTOTAL", "detail.subtotal": 1000, "detail.case": "example"}, "min": 1}
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "купон SALE10 даёт скидку 10% от subtotal с отбрасыванием долей рубля",
      "check": "test",
      "why_check": "тест coupon_floor с subtotal 999 проверяет, что discount = floor(999*0.1) = 99, что видно в логе события APP.DISCOUNT",
      "expect": [
        {"match": {"event": "APP.DISCOUNT", "detail.source": "coupon", "detail.coupon": "SALE10", "detail.discount": 99, "detail.case": "coupon_floor"}, "min": 1}
      ]
    },
    {
      "id": "C4",
      "text": "любой другой купон не даёт скидки",
      "check": "test",
      "why_check": "тест bad_coupon с неизвестным купоном логирует APP.COUPON_REJECTED; записей о ненулевой скидке от купона быть не должно",
      "expect": [
        {"match": {"event": "APP.COUPON_REJECTED", "detail.coupon": "MYSTERY", "detail.case": "bad_coupon"}, "min": 1},
        {"none": {"event": "APP.DISCOUNT", "detail.source": "coupon", "detail.case": "bad_coupon", "detail.discount": {"gt": 0}}}
      ]
    },
    {
      "id": "C5",
      "text": "купон null не даёт скидки",
      "check": "test",
      "why_check": "в тестах без купона нет записей о скидке от купона",
      "expect": [
        {"none": {"event": "APP.DISCOUNT", "detail.source": "coupon", "detail.case": "no_discount"}}
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C6",
      "text": "участник клуба без купона получает скидку 5% от subtotal с отбрасыванием долей",
      "check": "test",
      "why_check": "тест member_no_coupon: при subtotal 999 скидка floor(999*0.05)=49, что видно в логе APP.DISCOUNT с source=member",
      "expect": [
        {"match": {"event": "APP.DISCOUNT", "detail.source": "member", "detail.discount": 49, "detail.case": "member_no_coupon"}, "min": 1}
      ]
    },
    {
      "id": "C7",
      "text": "скидки не складываются: при действующем купоне участник получает только скидку купона",
      "check": "test",
      "why_check": "тест member_with_coupon: в логе есть запись APP.DISCOUNT с source=coupon, записей source=member нет",
      "expect": [
        {"match": {"event": "APP.DISCOUNT", "detail.source": "coupon", "detail.case": "member_with_coupon"}, "min": 1},
        {"none": {"event": "APP.DISCOUNT", "detail.source": "member", "detail.case": "member_with_coupon"}}
      ]
    },
    {
      "id": "C8",
      "text": "неучастник без купона не получает скидки",
      "check": "test",
      "why_check": "тест no_discount (member=false, купон null): записей APP.DISCOUNT нет",
      "expect": [
        {"none": {"event": "APP.DISCOUNT", "detail.case": "no_discount"}}
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C9",
      "text": "доставка стоит 300, если после скидки сумма меньше 3000",
      "check": "test",
      "why_check": "в тесте example лог содержит APP.SHIPPING со shipping=300",
      "expect": [
        {"match": {"event": "APP.SHIPPING", "detail.shipping": 300, "detail.case": "example"}, "min": 1}
      ]
    },
    {
      "id": "C10",
      "text": "если после скидки получилось 3000 или больше — доставка 0",
      "check": "test",
      "why_check": "тесты free_shipping (3200) и free_shipping_edge (ровно 3000) содержат APP.SHIPPING со shipping=0 и free=true",
      "expect": [
        {"match": {"event": "APP.SHIPPING", "detail.shipping": 0, "detail.free": true, "detail.case": "free_shipping"}, "min": 1},
        {"match": {"event": "APP.SHIPPING", "detail.shipping": 0, "detail.free": true, "detail.case": "free_shipping_edge"}, "min": 1}
      ]
    },
    {
      "id": "C11",
      "text": "за пустую корзину доставку не берут",
      "check": "test",
      "why_check": "тест empty_cart: лог содержит APP.SHIPPING со shipping=0 и empty=true; записи shipping=300 нет",
      "expect": [
        {"match": {"event": "APP.SHIPPING", "detail.shipping": 0, "detail.empty": true, "detail.case": "empty_cart"}, "min": 1},
        {"none": {"event": "APP.SHIPPING", "detail.shipping": 300, "detail.case": "empty_cart"}}
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C12",
      "text": "total равен subtotal минус discount плюс shipping",
      "check": "test",
      "why_check": "событие APP.TOTAL содержит все три слагаемых и итог; для example: 1000 - 100 + 300 = 1200",
      "expect": [
        {"match": {"event": "APP.TOTAL", "detail.subtotal": 1000, "detail.discount": 100, "detail.shipping": 300, "detail.total": 1200, "detail.case": "example"}, "min": 1}
      ]
    },
    {
      "id": "C13",
      "text": "все суммы целые (в рублях, без копеек)",
      "check": "test",
      "why_check": "события APP.SUBTOTAL, APP.DISCOUNT, APP.SHIPPING, APP.TOTAL логируют целые значения; тест coupon_floor (999, SALE10) подтверждает отбрасывание долей: total = 999 - 99 + 300 = 1200",
      "expect": [
        {"match": {"event": "APP.TOTAL", "detail.subtotal": 999, "detail.discount": 99, "detail.shipping": 300, "detail.total": 1200, "detail.case": "coupon_floor"}, "min": 1}
      ]
    }
  ]
}
>>>

<<<FILE src/app.py
import math

from src.log import emit

MID = "M-APP"


def solve(data: dict) -> dict:
    items = data.get("items") or []
    coupon = data.get("coupon")
    member = bool(data.get("member"))
    case = data.get("name") or "case"

    subtotal = 0
    for it in items:
        subtotal += int(it.get("price", 0)) * int(it.get("qty", 0))
    emit(MID, "APP.SUBTOTAL", "c-1", level="INFO", req=["REQ-0001"],
         detail={"subtotal": subtotal, "items_count": len(items), "case": case})

    discount = 0
    if coupon == "SALE10":
        discount = math.floor(subtotal * 10 / 100)
        emit(MID, "APP.DISCOUNT", "c-1", level="INFO", req=["REQ-0002"],
             detail={"source": "coupon", "coupon": "SALE10", "discount": discount, "case": case})
    elif coupon is not None:
        emit(MID, "APP.COUPON_REJECTED", "c-1", level="INFO", req=["REQ-0002"],
             detail={"coupon": coupon, "case": case})
    elif member:
        discount = math.floor(subtotal * 5 / 100)
        emit(MID, "APP.DISCOUNT", "c-1", level="INFO", req=["REQ-0003"],
             detail={"source": "member", "discount": discount, "case": case})

    if not items:
        shipping = 0
        emit(MID, "APP.SHIPPING", "c-1", level="INFO", req=["REQ-0004"],
             detail={"shipping": 0, "empty": True, "free": False, "case": case})
    elif subtotal - discount >= 3000:
        shipping = 0
        emit(MID, "APP.SHIPPING", "c-1", level="INFO", req=["REQ-0004"],
             detail={"shipping": 0, "empty": False, "free": True, "case": case})
    else:
        shipping = 300
        emit(MID, "APP.SHIPPING", "c-1", level="INFO", req=["REQ-0004"],
             detail={"shipping": 300, "empty": False, "free": False, "case": case})

    total = subtotal - discount + shipping
    emit(MID, "APP.TOTAL", "c-1", level="INFO", req=["REQ-0005"],
         detail={"subtotal": subtotal, "discount": discount,
                 "shipping": shipping, "total": total, "case": case})

    return {"subtotal": subtotal, "discount": discount,
            "shipping": shipping, "total": total}
>>>

<<<FILE scenario.json
[
  {"name": "example", "data": {"items": [{"sku": "a", "price": 500, "qty": 2}], "coupon": "SALE10", "member": false}},
  {"name": "coupon_floor", "data": {"items": [{"sku": "a", "price": 999, "qty": 1}], "coupon": "SALE10", "member": false}},
  {"name": "bad_coupon", "data": {"items": [{"sku": "a", "price": 500, "qty": 1}], "coupon": "MYSTERY", "member": false}},
  {"name": "member_no_coupon", "data": {"items": [{"sku": "a", "price": 999, "qty": 1}], "coupon": null, "member": true}},
  {"name": "member_with_coupon", "data": {"items": [{"sku": "a", "price": 500, "qty": 2}], "coupon": "SALE10", "member": true}},
  {"name": "no_discount", "data": {"items": [{"sku": "a", "price": 500, "qty": 1}], "coupon": null, "member": false}},
  {"name": "free_shipping", "data": {"items": [{"sku": "a", "price": 3200, "qty": 1}], "coupon": null, "member": false}},
  {"name": "free_shipping_edge", "data": {"items": [{"sku": "a", "price": 3000, "qty": 1}], "coupon": null, "member": false}},
  {"name": "empty_cart", "data": {"items": [], "coupon": null, "member": false}}
]
>>>

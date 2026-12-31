<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 9101, "completion_tokens": 2640, "total_tokens": 11741, "prompt_tokens_details": {"cached_tokens": 5600}, "completion_tokens_details": {"reasoning_tokens": 48}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00201315, "allowance": 0.00201315, "tokens": {"input": 3501, "output": 2640, "reasoning": 48, "cache_read": 5600, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{"REQ-0001": [{"id": "C1", "text": "В логе зафиксирован subtotal, равный сумме price*qty по всем позициям", "check": "test", "why_check": "событие APP.SUBTOTAL содержит вычисленную сумму и её можно сверить с ожидаемой для набора позиций", "expect": [{"match": {"event": "APP.SUBTOTAL", "detail.amount": 1000}, "min": 1}]}, {"id": "C2", "text": "Subtotal считается по каждой позиции с учётом qty (500*2=1000, а не 500)", "check": "test", "why_check": "если qty игнорируется, subtotal будет 500 и событие с 1000 не появится", "expect": [{"match": {"event": "APP.SUBTOTAL", "detail.amount": {"eq": 1000}}, "min": 1}, {"none": {"event": "APP.SUBTOTAL", "detail.amount": {"eq": 500}}}]}, {"id": "C3", "text": "Для пустой корзины subtotal равен 0", "check": "test", "why_check": "пустой список позиций даёт событие APP.SUBTOTAL с нулевой суммой", "expect": [{"match": {"event": "APP.SUBTOTAL", "detail.amount": 0}, "min": 1}]}], "REQ-0002": [{"id": "C4", "text": "Купон SALE10 даёт скидку 10% от subtotal с отбрасыванием долей рубля", "check": "test", "why_check": "событие APP.COUPON фиксирует применённый купон и размер скидки; при subtotal=1000 скидка обязана быть 100", "expect": [{"match": {"event": "APP.COUPON", "detail.code": "SALE10", "detail.discount": 100}, "min": 1}]}, {"id": "C5", "text": "Дробная часть скидки отбрасывается: subtotal=555 даёт скидку 55, а не 55.5", "check": "test", "why_check": "в логе видно целое значение скидки; значение 55.5 или 56 доказало бы нарушение", "expect": [{"match": {"event": "APP.COUPON", "detail.code": "SALE10", "detail.discount": 55}, "min": 1}, {"none": {"event": "APP.COUPON", "detail.discount": 55.5}}, {"none": {"event": "APP.COUPON", "detail.discount": 56}}]}, {"id": "C6", "text": "Незнакомый купон не даёт скидки", "check": "test", "why_check": "событие APP.COUPON с нулевой скидкой для неизвестного кода", "expect": [{"none": {"event": "APP.COUPON", "detail.code": "NOPE", "detail.discount": {"gt": 0}}}, {"match": {"event": "APP.COUPON", "detail.code": "NOPE", "detail.discount": 0}, "min": 1}]}], "REQ-0003": [{"id": "C7", "text": "Участник без купона получает скидку 5% от subtotal с отбрасыванием долей", "check": "test", "why_check": "событие APP.MEMBER_DISCOUNT фиксирует скидку; при subtotal=1000 она равна 50", "expect": [{"match": {"event": "APP.MEMBER_DISCOUNT", "detail.discount": 50}, "min": 1}]}, {"id": "C8", "text": "Участник с действующим купоном не получает членскую скидку — действует только купон", "check": "test", "why_check": "событие APP.MEMBER_DISCOUNT со скидкой больше 0 отсутствует, есть только APP.COUPON", "expect": [{"none": {"event": "APP.MEMBER_DISCOUNT", "detail.discount": {"gt": 0}}}, {"match": {"event": "APP.COUPON", "detail.code": "SALE10"}, "min": 1}]}, {"id": "C9", "text": "Не-участник без купона не получает никакой скидки", "check": "test", "why_check": "нет ни события купона со скидкой, ни членской скидки больше нуля", "expect": [{"none": {"event": "APP.COUPON", "detail.discount": {"gt": 0}}}, {"none": {"event": "APP.MEMBER_DISCOUNT", "detail.discount": {"gt": 0}}}]}], "REQ-0004": [{"id": "C10", "text": "Обычная доставка стоит 300", "check": "test", "why_check": "событие APP.SHIPPING фиксирует стоимость доставки", "expect": [{"match": {"event": "APP.SHIPPING", "detail.cost": 300}, "min": 1}]}, {"id": "C11", "text": "При сумме после скидки 3000 и больше доставка бесплатна", "check": "test", "why_check": "событие APP.SHIPPING с нулевой стоимостью и порогом после скидки в detail", "expect": [{"match": {"event": "APP.SHIPPING", "detail.cost": 0, "detail.after_discount": {"gte": 3000}}, "min": 1}]}, {"id": "C12", "text": "Порог проверяется по сумме после скидки, а не по subtotal", "check": "test", "why_check": "в логе видно и subtotal, и сумму после скидки; при subtotal=3000 и скидке 300 доставка платная (после скидки 2700 < 3000)", "expect": [{"match": {"event": "APP.SHIPPING", "detail.cost": 300, "detail.after_discount": 2700}, "min": 1}]}, {"id": "C13", "text": "За пустую корзину доставку не берут", "check": "test", "why_check": "для пустой корзины событие APP.SHIPPING имеет нулевую стоимость и признак empty", "expect": [{"match": {"event": "APP.SHIPPING", "detail.cost": 0, "detail.empty": true}, "min": 1}]}], "REQ-0005": [{"id": "C14", "text": "total равен subtotal минус discount плюс shipping и зафиксирован в логе", "check": "test", "why_check": "событие APP.TOTAL содержит все три слагаемых и итог; арифметику можно проверить по полям записи", "expect": [{"match": {"event": "APP.TOTAL", "detail.subtotal": 1000, "detail.discount": 100, "detail.shipping": 300, "detail.total": 1200}, "min": 1}]}, {"id": "C15", "text": "Итоговый ответ совпадает с расчётом и зафиксирован в логе", "check": "test", "why_check": "финальное событие APP.RESULT повторяет все поля результата", "expect": [{"match": {"event": "APP.RESULT", "detail.total": 1200}, "min": 1}, {"match": {"event": "APP.RESULT", "detail.total": 2700}, "min": 1}]}]}
>>>

<<<FILE src/app.py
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
>>>

<<<FILE scenario.json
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
>>>

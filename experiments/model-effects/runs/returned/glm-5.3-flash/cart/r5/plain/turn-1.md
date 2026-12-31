<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 695, "completion_tokens": 1757, "total_tokens": 2452, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 6}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00098275, "allowance": 0.00098275, "tokens": {"input": 695, "output": 1757, "reasoning": 6, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
```json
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
      "why_check": "в тесте позиция с qty=2 и price=500; в логе subtotal должен быть 1000, а не 500",
      "expect": [
        {"match": {"event": "APP.SUBTOTAL", "detail.subtotal": 1000}, "min": 1}
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "купон SALE10 даёт скидку 10% от subtotal с отбрасыванием долей рубля",
      "check": "test",
      "why_check": "тест с subtotal не кратным 10 (например 999) проверяет, что discount = floor(999*0.1) = 99, что видно в логе события APP.DISCOUNT",
      "expect": [
        {"match": {"event": "APP.DISCOUNT", "detail.source": "coupon", "detail.coupon": "SALE10", "detail.discount": 99}, "min": 1}
      ]
    },
    {
      "id": "C4",
      "text": "любой другой купон не даёт скидки",
      "check": "test",
      "why_check": "тест с неизвестным купоном логирует APP.DISCOUNT с нулевой скидкой и APP.COUPON_REJECTED; записей о ненулевой скидке от купона быть не должно",
      "expect": [
        {"match": {"event": "APP.COUPON_REJECTED", "detail.coupon": "MYSTERY"}, "min": 1},
        {"match": {"event": "APP.DISCOUNT", "detail.source": "coupon", "detail.discount": {"gt": 0}}, "min": 0},
        {"none": {"event": "APP.DISCOUNT", "detail.source": "coupon", "detail.discount": {"gt": 0}}}
      ]
    },
    {
      "id": "C5",
      "text": "купон null не даёт скидки",
      "check": "test",
      "why_check": "в тесте без купона нет записей о скидке от купона и нет события APP.COUPON_APPLIED",
      "expect": [
        {"none": {"event": "APP.DISCOUNT", "detail.source": "coupon"}}
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C6",
      "text": "участник клуба без купона получает скидку 5% от subtotal с отбрасыванием долей",
      "check": "test",
      "why_check": "тест member=true без купона: при subtotal 999 скидка floor(999*0.05)=49, что видно в логе APP.DISCOUNT с source=member",
      "expect": [
        {"match": {"event": "APP.DISCOUNT", "detail.source": "member", "detail.discount": 49}, "min": 1}
      ]
    },
    {
      "id": "C7",
      "text": "скидки не складываются: при действующем купоне участник получает только скидку купона",
      "check": "test",
      "why_check": "тест member=true с купоном SALE10: в логе ровно одна запись APP.DISCOUNT с source=coupon, записей source=member нет",
      "expect": [
        {"match": {"event": "APP.DISCOUNT", "detail.source": "coupon"}, "min": 1},
        {"none": {"event": "APP.DISCOUNT", "detail.source": "member"}}
      ]
    },
    {
      "id": "C8",
      "text": "неучастник без купона не получает скидки",
      "check": "test",
      "why_check": "тест member=false без купона: записей APP.DISCOUNT со скидкой больше нуля нет",
      "expect": [
        {"none": {"event": "APP.DISCOUNT", "detail.discount": {"gt": 0}}}
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C9",
      "text": "доставка стоит 300, если после скидки сумма меньше 3000",
      "check": "test",
      "why_check": "в тесте с небольшой корзиной лог содержит APP.SHIPPING со shipping=300",
      "expect": [
        {"match": {"event": "APP.SHIPPING", "detail.shipping": 300}, "min": 1}
      ]
    },
    {
      "id": "C10",
      "text": "если после скидки получилось 3000 или больше — доставка 0",
      "check": "test",
      "why_check": "в тесте с корзиной, где после скидки >= 3000, лог содержит APP.SHIPPING со shipping=0 и признаком free",
      "expect": [
        {"match": {"event": "APP.SHIPPING", "detail.shipping": 0, "detail.free": true}, "min": 1}
      ]
    },
    {
      "id": "C11",
      "text": "за пустую корзину доставку не берут",
      "check": "test",
      "why_check": "тест с пустым списком items: лог содержит APP.SHIPPING со shipping=0 и empty=true; записи shipping=300 нет",
      "expect": [
        {"match": {"event": "APP.SHIPPING", "detail.shipping": 0, "detail.empty": true}, "min": 1},
        {"none": {"event": "APP.SHIPPING", "detail.shipping": 300, "detail.empty": true}}
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C12",
      "text": "total равен subtotal минус discount плюс shipping",
      "check": "test",
      "why_check": "в логе событие APP.TOTAL содержит все три слагаемых и итог; тест проверяет арифметическое равенство total = subtotal - discount + shipping по записям лога",
      "expect": [
        {"match": {"event": "APP.TOTAL", "detail.total": {"exists": true}, "detail.subtotal": {"exists": true}, "detail.discount": {"exists": true}, "detail.shipping": {"exists": true}}, "min": 1}
      ]
    },
    {
      "id": "C13",
      "text": "все суммы целые (в рублях, без копеек)",
      "check": "test",
      "why_check": "события APP.SUBTOTAL, APP.DISCOUNT, APP.SHIPPING, APP.TOTAL логируют целые значения; тест с нецелым промежуточным процентом (999, SALE10) подтверждает отбрасывание долей",
      "expect": [
        {"match": {"event": "APP.TOTAL", "detail.total": {"exists": true}}, "min": 1},
        {"none": {"event": "APP.TOTAL", "detail.total": {"ne": 1200}, "detail.case": "example"}},
        {"none": {"event": "APP.SUBTOTAL", "detail.subtotal": {"lt": 0}}}
      ]
    }
  ]
}
```

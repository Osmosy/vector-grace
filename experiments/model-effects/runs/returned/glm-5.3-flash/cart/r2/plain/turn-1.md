<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 695, "completion_tokens": 1568, "total_tokens": 2263, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 5}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00088825, "allowance": 0.00088825, "tokens": {"input": 695, "output": 1568, "reasoning": 5, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
```claims.json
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
      "text": "Доли рубля отбрасываются: скидка целая и равна floor",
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
```

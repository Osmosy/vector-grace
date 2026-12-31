<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 695, "completion_tokens": 1582, "total_tokens": 2277, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 38}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00089525, "allowance": 0.00089525, "tokens": {"input": 695, "output": 1582, "reasoning": 38, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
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
      "why_check": "в логе должна быть запись об отклонённом купоне и не должно быть записи о применённом",
      "expect": [
        {"match": {"event": "APP.COUPON.REJECTED", "detail.coupon": "BOGUS"}, "min": 1},
        {"none": {"event": "APP.COUPON.APPLIED", "detail.coupon": "BOGUS"}}
      ]
    },
    {
      "id": "C5",
      "text": "доли рубля при скидке купона отбрасываются",
      "check": "test",
      "why_check": "при subtotal, не кратном 10, скидка должна быть floor; в логе видно точное значение discount",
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
      "why_check": "при купоне SALE10 должна быть запись о применённом купоне и не должно быть членской скидки",
      "expect": [
        {"match": {"event": "APP.COUPON.APPLIED", "detail.coupon": "SALE10"}, "min": 1},
        {"none": {"event": "APP.MEMBER.DISCOUNT"}}
      ]
    },
    {
      "id": "C8",
      "text": "не-участник без купона не получает никакой скидки",
      "check": "test",
      "why_check": "в логе не должно быть ни членской скидки, ни применённого купона",
      "expect": [
        {"none": {"event": "APP.MEMBER.DISCOUNT"}},
        {"none": {"event": "APP.COUPON.APPLIED"}}
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C9",
      "text": "доставка стоит 300, если после скидки меньше 3000",
      "check": "test",
      "why_check": "в логе видна запись доставки с суммой 300",
      "expect": [
        {"match": {"event": "APP.SHIPPING", "detail.shipping": 300}, "min": 1}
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
      "why_check": "при пустой корзине не должно быть записей доставки и позиций, а total равен 0",
      "expect": [
        {"none": {"event": "APP.SHIPPING", "detail.shipping": {"gt": 0}}},
        {"match": {"event": "APP.TOTAL", "detail.total": 0, "detail.empty_cart": true}, "min": 1}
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
      "why_check": "в логе поле detail.total итоговой записи — целое",
      "expect": [
        {"match": {"event": "APP.TOTAL", "detail.total": {"exists": true}}, "min": 1},
        {"none": {"event": "APP.TOTAL", "detail.total": {"ne": {"is_int": true}}}}
      ]
    }
  ]
}
>>>

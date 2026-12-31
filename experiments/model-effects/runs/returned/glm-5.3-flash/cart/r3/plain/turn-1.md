<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 695, "completion_tokens": 1394, "total_tokens": 2089, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 36}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00080125, "allowance": 0.00080125, "tokens": {"input": 695, "output": 1394, "reasoning": 36, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "subtotal равен сумме price*qty по всем позициям корзины",
      "check": "test",
      "why_check": "в логе фиксируется событие расчёта subtotal с итоговой суммой и числом позиций; для корзины с одной позицией 500*2 ожидается ровно 1000",
      "expect": [
        {"match": {"event": "APP.SUBTOTAL.COMPUTED", "detail.subtotal": 1000}, "min": 1},
        {"match": {"event": "APP.SUBTOTAL.COMPUTED", "detail.positions": 1}, "min": 1},
        {"none": {"event": "APP.SUBTOTAL.COMPUTED", "detail.subtotal": {"ne": 1000}}}
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C2",
      "text": "купон SALE10 даёт скидку 10% от subtotal с отбрасыванием доли рубля",
      "check": "test",
      "why_check": "событие применения купона содержит код купона, процент и вычисленную скидку; для subtotal=1000 ожидается ровно 100, доли рубля видны как целое значение",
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
      "why_check": "событие отклонённого купона фиксирует код и нулевую скидку; событие применения купона отсутствует",
      "expect": [
        {"match": {"event": "APP.COUPON.REJECTED", "detail.discount": 0}, "min": 1},
        {"none": {"event": "APP.COUPON.APPLIED"}}
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C4",
      "text": "участник клуба без купона получает скидку 5% с отбрасыванием доли рубля",
      "check": "test",
      "why_check": "событие членской скидки содержит флаг member и вычисленную скидку; для subtotal=1000 ожидается ровно 50",
      "expect": [
        {"match": {"event": "APP.MEMBER.DISCOUNT", "detail.member": true}, "min": 1},
        {"match": {"event": "APP.MEMBER.DISCOUNT", "detail.percent": 5}, "min": 1},
        {"match": {"event": "APP.MEMBER.DISCOUNT", "detail.discount": 50}, "min": 1},
        {"none": {"event": "APP.COUPON.APPLIED"}}
      ]
    },
    {
      "id": "C5",
      "text": "скидки не складываются: при действующем купоне членская скидка не применяется",
      "check": "test",
      "why_check": "при купоне SALE10 и member=true видно событие применения купона и отсутствие события членской скидки",
      "expect": [
        {"match": {"event": "APP.COUPON.APPLIED", "detail.coupon": "SALE10"}, "min": 1},
        {"none": {"event": "APP.MEMBER.DISCOUNT"}}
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


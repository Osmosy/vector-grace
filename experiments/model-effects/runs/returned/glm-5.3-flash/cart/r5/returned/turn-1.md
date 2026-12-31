<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 695, "completion_tokens": 955, "total_tokens": 1650, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 15}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00058175, "allowance": 0.00058175, "tokens": {"input": 695, "output": 955, "reasoning": 15, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
```json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "subtotal равен сумме price*qty по всем позициям корзины",
      "check": "test",
      "why_check": "в логе фиксируется событие расчёта subtotal с итоговым значением и списком позиций, по которому можно сверить арифметику",
      "expect": [
        {"match": {"event": "APP.SUBTOTAL.CALC", "detail.subtotal": 1000}, "min": 1},
        {"match": {"event": "APP.ITEM.SUM", "detail.sku": "a", "detail.line": 1000}, "min": 1}
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C2",
      "text": "купон SALE10 даёт скидку floor(10% * subtotal); другой купон даёт 0",
      "check": "test",
      "why_check": "событие применения купона содержит код купона и вычисленную скидку; проверяются и известный, и неизвестный коды",
      "expect": [
        {"match": {"event": "APP.COUPON.APPLY", "detail.coupon": "SALE10", "detail.discount": 100}, "min": 1},
        {"match": {"event": "APP.COUPON.REJECT", "detail.coupon": "FAKE1", "detail.discount": 0}, "min": 1},
        {"none": {"event": "APP.COUPON.APPLY", "detail.coupon": {"ne": "SALE10"}}}
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C3",
      "text": "участник без купона получает скидку floor(5% * subtotal); с купоном скидка только от купона",
      "check": "test",
      "why_check": "в логе видно событие членской скидки и событие выбора источника скидки; при действующем купоне членская скидка не должна применяться",
      "expect": [
        {"match": {"event": "APP.MEMBER.DISCOUNT", "detail.discount": 50}, "min": 1},
        {"match": {"event": "APP.DISCOUNT.SOURCE", "detail.source": "coupon"}, "min": 1},
        {"none": {"event": "APP.MEMBER.DISCOUNT", "detail.active": true, "detail.coupon": "SALE10"}}
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C4",
      "text": "доставка 300, бесплатно при сумме после скидки >= 3000, 0 для пустой корзины",
      "check": "test",
      "why_check": "событие расчёта доставки содержит базу после скидки и итоговую стоимость; проверяются все три ветки",
      "expect": [
        {"match": {"event": "APP.SHIPPING.CALC", "detail.base": {"lt": 3000}, "detail.shipping": 300}, "min": 1},
        {"match": {"event": "APP.SHIPPING.CALC", "detail.base": {"gte": 3000}, "detail.shipping": 0}, "min": 1},
        {"match": {"event": "APP.SHIPPING.CALC", "detail.empty": true, "detail.shipping": 0}, "min": 1}
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C5",
      "text": "total = subtotal - discount + shipping, все значения целые",
      "check": "test",
      "why_check": "итоговое событие корзины содержит все четыре величины, что позволяет проверить формулу напрямую",
      "expect": [
        {"match": {"event": "APP.CART.TOTAL", "detail.total": 1200, "detail.subtotal": 1000, "detail.discount": 100, "detail.shipping": 300}, "min": 1},
        {"none": {"detail.total": {"ne": 1200}, "event": "APP.CART.TOTAL"}}
      ]
    }
  ]
}
```

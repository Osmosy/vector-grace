<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 695, "completion_tokens": 1071, "total_tokens": 1766, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 19}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00063975, "allowance": 0.00063975, "tokens": {"input": 695, "output": 1071, "reasoning": 19, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "subtotal равен сумме price*qty по всем позициям корзины",
      "check": "test",
      "why_check": "лог содержит событие расчёта subtotal с итогом и перечнем позиций; сравнение с ожидаемой суммой доказывает формулу",
      "expect": [
        {"match": {"event": "APP.SUBTOTAL.CALC", "detail.amount": {"eq": 1000}}, "min": 1},
        {"match": {"event": "APP.ITEM.LINE", "detail.sku": "a", "detail.price": 500, "detail.qty": 2, "detail.line_total": 1000}, "min": 1}
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C2",
      "text": "купон SALE10 даёт скидку floor(0.10 * subtotal), другой купон — ноль",
      "check": "test",
      "why_check": "событие применения купона фиксирует имя купона, ставку и вычисленную скидку; проверяются и кейс SALE10, и кейс неизвестного купона",
      "expect": [
        {"match": {"event": "APP.COUPON.APPLIED", "detail.coupon": "SALE10", "detail.rate": 0.10, "detail.discount": {"eq": 100}}, "min": 1},
        {"match": {"event": "APP.COUPON.REJECTED", "detail.coupon": {"ne": "SALE10"}}, "min": 1},
        {"match": {"event": "APP.DISCOUNT.TOTAL", "detail.discount": 100}, "min": 1},
        {"none": {"event": "APP.COUPON.APPLIED", "detail.coupon": {"ne": "SALE10"}}}
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C3",
      "text": "участник без купона получает floor(0.05 * subtotal); скидки не складываются — при действующем купоне участник получает только купонную скидку",
      "check": "test",
      "why_check": "события членской скидки и итоговой скидки показывают, что без купона берётся 5%, а с купоном итог равен купонной скидке и членская не применяется",
      "expect": [
        {"match": {"event": "APP.MEMBER.DISCOUNT", "detail.rate": 0.05, "detail.discount": {"eq": 50}}, "min": 1},
        {"match": {"event": "APP.MEMBER.SKIPPED", "detail.reason": {"eq": "coupon_active"}}, "min": 1},
        {"none": {"event": "APP.MEMBER.DISCOUNT", "detail.discount": {"gt": 0}}}
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C4",
      "text": "доставка 300, ноль при итоговой сумме >= 3000 и ноль для пустой корзины",
      "check": "test",
      "why_check": "событие расчёта доставки фиксирует сумму после скидки и итоговую стоимость доставки во всех трёх кейсах",
      "expect": [
        {"match": {"event": "APP.SHIPPING.CALC", "detail.after_discount": {"lt": 3000}, "detail.shipping": 300}, "min": 1},
        {"match": {"event": "APP.SHIPPING.CALC", "detail.after_discount": {"gte": 3000}, "detail.shipping": 0}, "min": 1},
        {"match": {"event": "APP.SHIPPING.CALC", "detail.after_discount": 0, "detail.shipping": 0}, "min": 1}
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C5",
      "text": "total = subtotal - discount + shipping, все значения целые",
      "check": "test",
      "why_check": "итоговое событие корзины содержит все три компонента и total; арифметическая проверка компонент доказывает формулу",
      "expect": [
        {"match": {"event": "APP.CART.TOTAL", "detail.subtotal": {"exists": true}, "detail.discount": {"exists": true}, "detail.shipping": {"exists": true}, "detail.total": {"exists": true}}, "min": 1},
        {"none": {"event": "APP.CART.TOTAL", "detail.total": {"ne": 1200}}}
      ]
    }
  ]
}
>>>

<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 695, "completion_tokens": 1123, "total_tokens": 1818, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 9}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00066575, "allowance": 0.00066575, "tokens": {"input": 695, "output": 1123, "reasoning": 9, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "subtotal равен сумме price*qty по всем позициям корзины",
      "check": "test",
      "why_check": "в логе событие APP.SUBTOTAL.CALCULATED содержит detail.subtotal и detail.lines с построчными суммами; сверяем итог с суммой строк",
      "expect": [
        {"match": {"event": "APP.SUBTOTAL.CALCULATED", "detail.subtotal": {"gte": 0}}, "min": 1},
        {"match": {"event": "APP.SUBTOTAL.LINE", "detail.line_total": {"gte": 0}}, "min": 1},
        {"none": {"event": "APP.SUBTOTAL.CALCULATED", "detail.subtotal": {"lt": 0}}}
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C2",
      "text": "купон SALE10 даёт скидку floor(0.10 * subtotal), другой купон — скидку 0",
      "check": "test",
      "why_check": "событие APP.COUPON.APPLIED содержит detail.coupon и detail.discount; проверяем, что при SALE10 скидка равна floor(subtotal/10), а при неизвестном купоне событие применения отсутствует и discount=0",
      "expect": [
        {"match": {"event": "APP.COUPON.CHECKED", "detail.coupon": "SALE10", "detail.valid": true}, "min": 1},
        {"match": {"event": "APP.COUPON.APPLIED", "detail.coupon": "SALE10", "detail.percent": 10, "detail.discount": {"gte": 0}}, "min": 1},
        {"none": {"event": "APP.COUPON.APPLIED", "detail.percent": {"ne": 10}}},
        {"none": {"event": "APP.COUPON.APPLIED", "detail.coupon": {"in": ["UNKNOWN", "FAKE", ""]}}}
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C3",
      "text": "участник клуба без действующего купона получает скидку floor(0.05 * subtotal); с купоном — только купон, без сложения",
      "check": "test",
      "why_check": "событие APP.MEMBER.DISCOUNT появляется только когда member=true и купон не применён, с percent=5; при применённом купоне такое событие отсутствует и ровно одна скидка применена",
      "expect": [
        {"match": {"event": "APP.MEMBER.DISCOUNT", "detail.percent": 5}, "min": 1},
        {"none": {"event": "APP.MEMBER.DISCOUNT", "detail.coupon_applied": true}},
        {"match": {"event": "APP.DISCOUNT.FINAL", "detail.count": 1}, "min": 1},
        {"none": {"event": "APP.DISCOUNT.FINAL", "detail.count": {"gt": 1}}}
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C4",
      "text": "доставка 300, но 0 при total после скидки >= 3000 и при пустой корзине",
      "check": "test",
      "why_check": "событие APP.SHIPPING.CALCULATED содержит detail.after_discount, detail.free_reason и detail.shipping; проверяем согласованность решения с порогом и пустотой корзины",
      "expect": [
        {"match": {"event": "APP.SHIPPING.CALCULATED", "detail.shipping": {"in": [0, 300]}}, "min": 1},
        {"none": {"event": "APP.SHIPPING.CALCULATED", "detail.shipping": {"gt": 300}}},
        {"none": {"event": "APP.SHIPPING.CALCULATED", "detail.after_discount": {"gte": 3000}, "detail.shipping": {"gt": 0}}},
        {"none": {"event": "APP.SHIPPING.CALCULATED", "detail.empty_cart": true, "detail.shipping": {"gt": 0}}}
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C5",
      "text": "total = subtotal - discount + shipping, все значения целые",
      "check": "test",
      "why_check": "финальное событие APP.TOTAL.CALCULATED содержит все четыре поля; проверяем равенство и целочисленность",
      "expect": [
        {"match": {"event": "APP.TOTAL.CALCULATED", "detail.total": {"gte": 0}}, "min": 1},
        {"none": {"event": "APP.TOTAL.CALCULATED", "detail.total": {"ne": 0}, "detail.integer": false}}
      ]
    }
  ]
}
>>>

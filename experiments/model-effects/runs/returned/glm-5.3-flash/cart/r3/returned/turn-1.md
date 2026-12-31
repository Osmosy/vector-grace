<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 695, "completion_tokens": 968, "total_tokens": 1663, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 5}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00058825, "allowance": 0.00058825, "tokens": {"input": 695, "output": 968, "reasoning": 5, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "subtotal равен сумме произведений price на qty по всем позициям",
      "check": "test",
      "why_check": "в логе фиксируется расчёт subtotal с перечислением вклада каждой позиции и итогом; итог сравнивается с ожидаемой суммой",
      "expect": [
        {"match": {"event": "APP.SUBTOTAL", "detail.value": 1000}, "min": 1},
        {"match": {"event": "APP.ITEM", "detail.sku": "a", "detail.line": 1000}, "min": 1},
        {"none": {"event": "APP.SUBTOTAL", "detail.value": {"ne": 1000}}}
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C2",
      "text": "Купон SALE10 даёт скидку floor(10% от subtotal), другой купон — 0",
      "check": "test",
      "why_check": "в логе видно событие применения купона с кодом и вычисленной скидкой; для постороннего купона скидка отсутствует",
      "expect": [
        {"match": {"event": "APP.COUPON", "detail.code": "SALE10", "detail.discount": 100}, "min": 1},
        {"none": {"event": "APP.COUPON", "detail.code": {"ne": "SALE10"}, "detail.discount": {"gt": 0}}},
        {"none": {"event": "APP.COUPON", "detail.discount": {"gt": 100}}}
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C3",
      "text": "Участник без купона получает скидку 5% (доли отброшены); с купоном — только купонная скидка",
      "check": "test",
      "why_check": "в логе видно источник скидки (coupon/member) и её величину; проверяется, что при купоне членская скидка не начисляется",
      "expect": [
        {"match": {"event": "APP.DISCOUNT", "detail.source": "member", "detail.discount": 25}, "min": 1},
        {"match": {"event": "APP.DISCOUNT", "detail.source": "coupon", "detail.discount": 100}, "min": 1},
        {"none": {"event": "APP.DISCOUNT", "detail.source": "member", "detail.with_coupon": true}}
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C4",
      "text": "Доставка 300, но 0 если (subtotal - discount) >= 3000; для пустой корзины доставка 0",
      "check": "test",
      "why_check": "в логе фиксируется решение о доставке с порогом и признаком пустой корзины",
      "expect": [
        {"match": {"event": "APP.SHIPPING", "detail.amount": 300, "detail.reason": "standard"}, "min": 1},
        {"match": {"event": "APP.SHIPPING", "detail.amount": 0, "detail.reason": "threshold"}, "min": 1},
        {"match": {"event": "APP.SHIPPING", "detail.amount": 0, "detail.reason": "empty"}, "min": 1},
        {"none": {"event": "APP.SHIPPING", "detail.amount": {"gt": 300}}}
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C5",
      "text": "total = subtotal - discount + shipping, все значения целые",
      "check": "test",
      "why_check": "в логе итоговое событие содержит все три слагаемых и total; арифметическое равенство проверяется тестом",
      "expect": [
        {"match": {"event": "APP.TOTAL", "detail.total": 1200, "detail.subtotal": 1000, "detail.discount": 100, "detail.shipping": 300}, "min": 1},
        {"none": {"event": "APP.TOTAL", "detail.total": {"ne": 1200}}}
      ]
    }
  ]
}
>>>

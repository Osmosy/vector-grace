<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 786, "completion_tokens": 14285, "total_tokens": 15071, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 11584}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0173778, "allowance": 0.01042668, "tokens": {"input": 786, "output": 14285, "reasoning": 11584, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Для каждой обработанной строки корзины стоимость строки равна price*qty.",
      "check": "test",
      "why_check": "Событие APP.ITEMTOTAL содержит difference = line_total - price*qty; нулевая разница подтверждает умножение цены на количество, а отсутствие ненулевых разниц — корректность всех строк.",
      "expect": [
        {
          "match": {
            "event": "APP.ITEMTOTAL",
            "detail.difference": 0,
            "detail.line_total": {"exists": true}
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.ITEMTOTAL",
            "detail.difference": {"ne": 0}
          }
        }
      ]
    },
    {
      "id": "C2",
      "text": "subtotal равен сумме стоимостей всех строк корзины.",
      "check": "test",
      "why_check": "Событие APP.SUBTOTAL содержит subtotal и difference = subtotal - сумма line_total; нулевая разница и отсутствие ненулевых подтверждают REQ-0001.",
      "expect": [
        {
          "match": {
            "event": "APP.SUBTOTAL",
            "detail.subtotal": {"exists": true},
            "detail.difference": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.SUBTOTAL",
            "detail.difference": {"ne": 0}
          }
        }
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "Купон SALE10 даёт ровно 10% от subtotal, а дробная часть рубля отбрасывается вниз.",
      "check": "test",
      "why_check": "APP.COUPONEVAL пишет coupon, valid, percent, discount и remainder = subtotal*percent - discount*100. Для SALE10 percent равен 10, а remainder всегда лежит в диапазоне 0..99, что эквивалентно discount = floor(subtotal*10/100).",
      "expect": [
        {
          "match": {
            "event": "APP.COUPONEVAL",
            "detail.coupon": "SALE10",
            "detail.valid": true,
            "detail.percent": 10,
            "detail.discount": {"exists": true},
            "detail.remainder": {"exists": true}
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.COUPONEVAL",
            "detail.coupon": "SALE10",
            "detail.valid": true,
            "detail.percent": {"ne": 10}
          }
        },
        {
          "none": {
            "event": "APP.COUPONEVAL",
            "detail.coupon": "SALE10",
            "detail.valid": true,
            "detail.remainder": {"lt": 0}
          }
        },
        {
          "none": {
            "event": "APP.COUPONEVAL",
            "detail.coupon": "SALE10",
            "detail.valid": true,
            "detail.remainder": {"gte": 100}
          }
        }
      ]
    },
    {
      "id": "C4",
      "text": "Любой купон, кроме SALE10, не даёт скидки.",
      "check": "test",
      "why_check": "В APP.COUPONEVAL недействительный купон получает valid=false и discount=0; ненулевая скидка для него запрещена.",
      "expect": [
        {
          "match": {
            "event": "APP.COUPONEVAL",
            "detail.valid": false,
            "detail.discount": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.COUPONEVAL",
            "detail.valid": false,
            "detail.discount": {"ne": 0}
          }
        }
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C5",
      "text": "Участник клуба без действующего купона получает скидку ровно 5% с отбрасыванием дробной части рубля.",
      "check": "test",
      "why_check": "APP.DISCOUNTSELECT содержит member, coupon_active, source, percent и remainder. При member=true и coupon_active=false выбирается MEMBER5 с percent=5, а remainder в диапазоне 0..99 подтверждает округление вниз.",
      "expect": [
        {
          "match": {
            "event": "APP.DISCOUNTSELECT",
            "detail.member": true,
            "detail.coupon_active": false,
            "detail.source": "MEMBER5",
            "detail.percent": 5,
            "detail.discount": {"exists": true},
            "detail.remainder": {"exists": true}
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.DISCOUNTSELECT",
            "detail.member": true,
            "detail.coupon_active": false,
            "detail.source": {"ne": "MEMBER5"}
          }
        },
        {
          "none": {
            "event": "APP.DISCOUNTSELECT",
            "detail.member": true,
            "detail.coupon_active": false,
            "detail.percent": {"ne": 5}
          }
        },
        {
          "none": {
            "event": "APP.DISCOUNTSELECT",
            "detail.member": true,
            "detail.coupon_active": false,
            "detail.remainder": {"lt": 0}
          }
        },
        {
          "none": {
            "event": "APP.DISCOUNTSELECT",
            "detail.member": true,
            "detail.coupon_active": false,
            "detail.remainder": {"gte": 100}
          }
        }
      ]
    },
    {
      "id": "C6",
      "text": "При действующем купоне применяется только купонная скидка, скидка участника не складывается с ней.",
      "check": "test",
      "why_check": "APP.DISCOUNTSELECT при coupon_active=true обязан иметь source=SALE10 и percent=10; одновременно member_discount_applied=true или иной источник скидки запрещены.",
      "expect": [
        {
          "match": {
            "event": "APP.DISCOUNTSELECT",
            "detail.coupon_active": true,
            "detail.source": "SALE10",
            "detail.percent": 10
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.DISCOUNTSELECT",
            "detail.coupon_active": true,
            "detail.member_discount_applied": true
          }
        },
        {
          "none": {
            "event": "APP.DISCOUNTSELECT",
            "detail.coupon_active": true,
            "detail.source": {"ne": "SALE10"}
          }
        },
        {
          "none": {
            "event": "APP.DISCOUNTSELECT",
            "detail.coupon_active": true,
            "detail.percent": {"ne": 10}
          }
        }
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C7",
      "text": "Для непустой корзины со стоимостью после скидки меньше 3000 доставка стоит 300.",
      "check": "test",
      "why_check": "APP.SHIPPING содержит empty_cart, threshold_reached и shipping; при threshold_reached=false и непустой корзине shipping обязан быть равен 300.",
      "expect": [
        {
          "match": {
            "event": "APP.SHIPPING",
            "detail.empty_cart": false,
            "detail.threshold_reached": false,
            "detail.shipping": 300
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.SHIPPING",
            "detail.empty_cart": false,
            "detail.threshold_reached": false,
            "detail.shipping": {"ne": 300}
          }
        }
      ]
    },
    {
      "id": "C8",
      "text": "При стоимости после скидки 3000 или больше доставка бесплатна, а порог срабатывает включительно.",
      "check": "test",
      "why_check": "APP.SHIPPING пишет after_discount, threshold_reached и shipping. При threshold_reached=true shipping равен 0; запрещены threshold_reached=true при after_discount<3000 и threshold_reached=false при after_discount>=3000.",
      "expect": [
        {
          "match": {
            "event": "APP.SHIPPING",
            "detail.empty_cart": false,
            "detail.threshold_reached": true,
            "detail.after_discount": {"gte": 3000},
            "detail.shipping": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.SHIPPING",
            "detail.empty_cart": false,
            "detail.threshold_reached": true,
            "detail.shipping": {"ne": 0}
          }
        },
        {
          "none": {
            "event": "APP.SHIPPING",
            "detail.empty_cart": false,
            "detail.threshold_reached": true,
            "detail.after_discount": {"lt": 3000}
          }
        },
        {
          "none": {
            "event": "APP.SHIPPING",
            "detail.empty_cart": false,
            "detail.threshold_reached": false,
            "detail.after_discount": {"gte": 3000}
          }
        }
      ]
    },
    {
      "id": "C9",
      "text": "За пустую корзину доставка не берётся.",
      "check": "test",
      "why_check": "APP.SHIPPING при empty_cart=true обязан писать shipping=0; ненулевая доставка для пустой корзины запрещена.",
      "expect": [
        {
          "match": {
            "event": "APP.SHIPPING",
            "detail.empty_cart": true,
            "detail.shipping": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.SHIPPING",
            "detail.empty_cart": true,
            "detail.shipping": {"ne": 0}
          }
        }
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C10",
      "text": "Итоговая сумма равна subtotal - discount + shipping для каждого расчёта.",
      "check": "test",
      "why_check": "Событие APP.TOTAL содержит subtotal, discount, shipping, total и difference = total - (subtotal - discount + shipping); нулевая разница и отсутствие ненулевых доказывают формулу.",
      "expect": [
        {
          "match": {
            "event": "APP.TOTAL",
            "detail.subtotal": {"exists": true},
            "detail.discount": {"exists": true},
            "detail.shipping": {"exists": true},
            "detail.total": {"exists": true},
            "detail.difference": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.TOTAL",
            "detail.difference": {"ne": 0}
          }
        }
      ]
    }
  ]
}
>>>

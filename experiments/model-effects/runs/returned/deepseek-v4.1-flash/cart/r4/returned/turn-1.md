<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 786, "completion_tokens": 10119, "total_tokens": 10905, "prompt_tokens_details": {"cached_tokens": 256}, "completion_tokens_details": {"reasoning_tokens": 6960}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00615167, "allowance": 0.003691, "tokens": {"input": 530, "output": 10119, "reasoning": 6960, "cache_read": 256, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Стоимость каждой позиции залогирована как произведение цены на количество, а подытог — как сумма стоимостей позиций.",
      "check": "test",
      "why_check": "В логе присутствуют исходные price, qty и вычисленный line_total, а запись о подытоге содержит subtotal и признак сверки со строками.",
      "expect": [
        {
          "match": {
            "event": "APP.ITEM.PRICED",
            "detail.formula": "PRICE_TIMES_QTY",
            "detail.price": {"exists": true},
            "detail.qty": {"exists": true},
            "detail.line_total": {"exists": true}
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.SUBTOTAL.COMPUTED",
            "detail.rule": "SUM_ITEM_LINE_TOTALS",
            "detail.subtotal": {"exists": true},
            "detail.item_count": {"exists": true},
            "detail.reconciles_line_totals": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.SUBTOTAL.COMPUTED",
            "detail.reconciles_line_totals": false
          }
        }
      ]
    },
    {
      "id": "C2",
      "text": "Для пустой корзины подытог равен нулю.",
      "check": "test",
      "why_check": "Пустая корзина в логе имеет item_count=0 и subtotal=0.",
      "expect": [
        {
          "match": {
            "event": "APP.SUBTOTAL.COMPUTED",
            "detail.item_count": 0,
            "detail.subtotal": 0
          },
          "min": 1
        }
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "Купон SALE10 применяется к subtotal со ставкой 10 процентов.",
      "check": "test",
      "why_check": "Запись о применённом купоне содержит код SALE10, ставку 10, базу subtotal и вычисленную скидку.",
      "expect": [
        {
          "match": {
            "event": "APP.COUPON.DISCOUNT_APPLIED",
            "detail.coupon": "SALE10",
            "detail.percent": 10,
            "detail.base": "subtotal",
            "detail.rounding": "floor",
            "detail.discount": {"exists": true}
          },
          "min": 1
        }
      ]
    },
    {
      "id": "C4",
      "text": "Доли рубля при расчёте скидки по SALE10 отбрасываются.",
      "check": "test",
      "why_check": "В логе есть случай с ненулевой отброшенной дробной частью, где зафиксированы исходная величина и итоговая целая скидка.",
      "expect": [
        {
          "match": {
            "event": "APP.COUPON.DISCOUNT_APPLIED",
            "detail.coupon": "SALE10",
            "detail.rounding": "floor",
            "detail.raw_discount": {"exists": true},
            "detail.discount": {"exists": true},
            "detail.remainder_dropped": true
          },
          "min": 1
        }
      ]
    },
    {
      "id": "C5",
      "text": "Любой купон, кроме SALE10, не создаёт купонную скидку.",
      "check": "test",
      "why_check": "Неизвестный купон присутствует в записи об отклонении, а записей о применении другого купона нет.",
      "expect": [
        {
          "match": {
            "event": "APP.COUPON.DISCOUNT_SKIPPED",
            "detail.reason": "UNKNOWN_COUPON",
            "detail.coupon": {"exists": true}
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.COUPON.DISCOUNT_APPLIED",
            "detail.coupon": {"ne": "SALE10"}
          }
        }
      ]
    },
    {
      "id": "C6",
      "text": "При отсутствии купона купонная скидка не применяется.",
      "check": "test",
      "why_check": "В логе есть пропуск по причине NO_COUPON и нет применённой купонной скидки с coupon=null.",
      "expect": [
        {
          "match": {
            "event": "APP.COUPON.DISCOUNT_SKIPPED",
            "detail.reason": "NO_COUPON",
            "detail.coupon": null
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.COUPON.DISCOUNT_APPLIED",
            "detail.coupon": null
          }
        }
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C7",
      "text": "Участник клуба без действующего купона получает скидку 5 процентов от subtotal.",
      "check": "test",
      "why_check": "Запись о применении участнической скидки содержит ставку 5, базу subtotal, отсутствие активного купона и величину скидки.",
      "expect": [
        {
          "match": {
            "event": "APP.MEMBER.DISCOUNT_APPLIED",
            "detail.percent": 5,
            "detail.base": "subtotal",
            "detail.rounding": "floor",
            "detail.coupon_active": false,
            "detail.is_member": true,
            "detail.discount": {"exists": true}
          },
          "min": 1
        }
      ]
    },
    {
      "id": "C8",
      "text": "Доли рубля при участнической скидке отбрасываются.",
      "check": "test",
      "why_check": "В логе есть случай участнической скидки с ненулевой отброшенной дробной частью.",
      "expect": [
        {
          "match": {
            "event": "APP.MEMBER.DISCOUNT_APPLIED",
            "detail.remainder_dropped": true,
            "detail.raw_discount": {"exists": true},
            "detail.discount": {"exists": true}
          },
          "min": 1
        }
      ]
    },
    {
      "id": "C9",
      "text": "Участническая скидка не складывается с купонной: при действующем купоне применяется только купон.",
      "check": "test",
      "why_check": "Для участника с действующим купоном есть запись о пропуске участнической скидки, а записей о её применении при активном купоне нет.",
      "expect": [
        {
          "match": {
            "event": "APP.MEMBER.DISCOUNT_SKIPPED",
            "detail.reason": "ACTIVE_COUPON",
            "detail.is_member": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.MEMBER.DISCOUNT_APPLIED",
            "detail.coupon_active": true
          }
        }
      ]
    },
    {
      "id": "C10",
      "text": "Неучастник клуба не получает участническую скидку.",
      "check": "test",
      "why_check": "В логе отсутствуют записи о применении участнической скидки к is_member=false.",
      "expect": [
        {
          "none": {
            "event": "APP.MEMBER.DISCOUNT_APPLIED",
            "detail.is_member": false
          }
        }
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C11",
      "text": "Для непустой корзины с суммой после скидки ниже 3000 доставка стоит 300.",
      "check": "test",
      "why_check": "В логе есть расчёт по базе subtotal_minus_discount, где порог не достигнут, корзина не пуста и shipping=300.",
      "expect": [
        {
          "match": {
            "event": "APP.SHIPPING.COMPUTED",
            "detail.base": "subtotal_minus_discount",
            "detail.empty_cart": false,
            "detail.threshold_met": false,
            "detail.shipping": 300
          },
          "min": 1
        }
      ]
    },
    {
      "id": "C12",
      "text": "При сумме после скидки ровно 3000 доставка бесплатна.",
      "check": "test",
      "why_check": "Граничный случай с post_discount=3000 залогирован с shipping=0 и правилом GTE.",
      "expect": [
        {
          "match": {
            "event": "APP.SHIPPING.COMPUTED",
            "detail.base": "subtotal_minus_discount",
            "detail.post_discount": 3000,
            "detail.threshold": 3000,
            "detail.threshold_operator": "GTE",
            "detail.threshold_met": true,
            "detail.shipping": 0
          },
          "min": 1
        }
      ]
    },
    {
      "id": "C13",
      "text": "При сумме после скидки больше 3000 доставка бесплатна.",
      "check": "test",
      "why_check": "В логе есть запись с post_discount>3000, достигнутым порогом и shipping=0.",
      "expect": [
        {
          "match": {
            "event": "APP.SHIPPING.COMPUTED",
            "detail.post_discount": {"gt": 3000},
            "detail.threshold_met": true,
            "detail.shipping": 0
          },
          "min": 1
        }
      ]
    },
    {
      "id": "C14",
      "text": "За пустую корзину доставка не берётся.",
      "check": "test",
      "why_check": "Пустая корзина залогирована с empty_cart=true, причиной EMPTY_CART и shipping=0.",
      "expect": [
        {
          "match": {
            "event": "APP.SHIPPING.COMPUTED",
            "detail.empty_cart": true,
            "detail.reason": "EMPTY_CART",
            "detail.shipping": 0
          },
          "min": 1
        }
      ]
    },
    {
      "id": "C15",
      "text": "Не существует расчёта доставки, нарушающего порог или правило пустой корзины.",
      "check": "test",
      "why_check": "В логе нет платной доставки при достигнутом пороге, платной доставки для пустой корзины или тарифа, отличного от 300, ниже порога.",
      "expect": [
        {
          "none": {
            "event": "APP.SHIPPING.COMPUTED",
            "detail.post_discount": {"gte": 3000},
            "detail.shipping": {"gt": 0}
          }
        },
        {
          "none": {
            "event": "APP.SHIPPING.COMPUTED",
            "detail.empty_cart": true,
            "detail.shipping": {"gt": 0}
          }
        },
        {
          "none": {
            "event": "APP.SHIPPING.COMPUTED",
            "detail.empty_cart": false,
            "detail.threshold_met": false,
            "detail.shipping": {"ne": 300}
          }
        }
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C16",
      "text": "Итоговая сумма вычисляется как subtotal минус discount плюс shipping.",
      "check": "test",
      "why_check": "Каждая запись об итоге содержит все операнды и результат, имя формулы и успешный результат проверки соотношения.",
      "expect": [
        {
          "match": {
            "event": "APP.TOTAL.COMPUTED",
            "detail.formula": "SUBTOTAL_MINUS_DISCOUNT_PLUS_SHIPPING",
            "detail.subtotal": {"exists": true},
            "detail.discount": {"exists": true},
            "detail.shipping": {"exists": true},
            "detail.total": {"exists": true},
            "detail.relation_ok": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.TOTAL.COMPUTED",
            "detail.relation_ok": false
          }
        }
      ]
    },
    {
      "id": "C17",
      "text": "Для контрольного примера из постановки итог равен 1200.",
      "check": "test",
      "why_check": "В логе зафиксирован расчёт с subtotal=1000, discount=100, shipping=300 и total=1200.",
      "expect": [
        {
          "match": {
            "event": "APP.TOTAL.COMPUTED",
            "detail.subtotal": 1000,
            "detail.discount": 100,
            "detail.shipping": 300,
            "detail.total": 1200
          },
          "min": 1
        }
      ]
    }
  ]
}
>>>

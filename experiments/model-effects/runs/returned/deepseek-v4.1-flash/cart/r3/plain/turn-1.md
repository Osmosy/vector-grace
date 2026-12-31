<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 786, "completion_tokens": 9262, "total_tokens": 10048, "prompt_tokens_details": {"cached_tokens": 512}, "completion_tokens_details": {"reasoning_tokens": 6118}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.01119967, "allowance": 0.0067198, "tokens": {"input": 274, "output": 9262, "reasoning": 6118, "cache_read": 512, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Стоимость каждой строки корзины равна цене товара, умноженной на его количество",
      "check": "test",
      "why_check": "В логе каждой строки фиксируются цена, количество и полученная стоимость; тест содержит количество больше одного и несколько строк.",
      "expect": [
        {
          "match": {
            "event": "APP.ITEM",
            "detail.scenario": "subtotal_multi",
            "detail.sku": "a",
            "detail.price": 500,
            "detail.qty": 2,
            "detail.line_total": 1000
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.ITEM",
            "detail.scenario": "subtotal_multi",
            "detail.sku": "b",
            "detail.price": 250,
            "detail.qty": 3,
            "detail.line_total": 750
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.ITEM",
            "detail.scenario": "subtotal_multi",
            "detail.sku": "a",
            "detail.line_total": {"ne": 1000}
          }
        },
        {
          "none": {
            "event": "APP.ITEM",
            "detail.scenario": "subtotal_multi",
            "detail.sku": "b",
            "detail.line_total": {"ne": 750}
          }
        }
      ]
    },
    {
      "id": "C2",
      "text": "Subtotal равен сумме стоимостей всех строк корзины",
      "check": "test",
      "why_check": "Запись APP.SUBTOTAL содержит итог 1000 + 750 = 1750 и число строк 2 для того же сценария.",
      "expect": [
        {
          "match": {
            "event": "APP.SUBTOTAL",
            "detail.scenario": "subtotal_multi",
            "detail.item_count": 2,
            "detail.subtotal": 1750
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.SUBTOTAL",
            "detail.scenario": "subtotal_multi",
            "detail.subtotal": {"ne": 1750}
          }
        }
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "Купон SALE10 даёт скидку 10 % с отбрасыванием доли рубля",
      "check": "test",
      "why_check": "Для subtotal 1005 записана скидка 100, а не 100.5 или 101, что одновременно проверяет ставку 10 % и отбрасывание дробной части.",
      "expect": [
        {
          "match": {
            "event": "APP.DISCOUNT",
            "detail.scenario": "sale10_floor",
            "detail.coupon_present": true,
            "detail.coupon": "SALE10",
            "detail.subtotal": 1005,
            "detail.discount": 100,
            "detail.source": "COUPON",
            "detail.applied": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.DISCOUNT",
            "detail.scenario": "sale10_floor",
            "detail.discount": {"ne": 100}
          }
        }
      ]
    },
    {
      "id": "C4",
      "text": "Любой другой купон не даёт скидки; отсутствие купона также не даёт скидки",
      "check": "test",
      "why_check": "Сценарии с купоном OTHER и с coupon = null записывают нулевую скидку и признак неприменения.",
      "expect": [
        {
          "match": {
            "event": "APP.DISCOUNT",
            "detail.scenario": "other_coupon",
            "detail.coupon_present": true,
            "detail.coupon": "OTHER",
            "detail.discount": 0,
            "detail.source": "NONE",
            "detail.applied": false
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.DISCOUNT",
            "detail.scenario": "no_coupon_guest",
            "detail.coupon_present": false,
            "detail.discount": 0,
            "detail.source": "NONE",
            "detail.applied": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.DISCOUNT",
            "detail.scenario": "other_coupon",
            "detail.discount": {"ne": 0}
          }
        },
        {
          "none": {
            "event": "APP.DISCOUNT",
            "detail.scenario": "no_coupon_guest",
            "detail.discount": {"ne": 0}
          }
        }
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C5",
      "text": "Участник клуба без действующего купона получает 5 % от subtotal с отбрасыванием доли рубля",
      "check": "test",
      "why_check": "Для subtotal 1051 и участника без купона записана скидка 52, то есть floor(52.55), с источником MEMBER.",
      "expect": [
        {
          "match": {
            "event": "APP.DISCOUNT",
            "detail.scenario": "member_no_coupon",
            "detail.member": true,
            "detail.coupon_active": false,
            "detail.subtotal": 1051,
            "detail.discount": 52,
            "detail.source": "MEMBER",
            "detail.member_applied": true,
            "detail.coupon_applied": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.DISCOUNT",
            "detail.scenario": "member_no_coupon",
            "detail.discount": {"ne": 52}
          }
        }
      ]
    },
    {
      "id": "C6",
      "text": "Скидка участника не складывается с действующим купоном: применяется только купон",
      "check": "test",
      "why_check": "Для участника с SALE10 и subtotal 1005 записана только купонная скидка 100; отдельная скидка участника равна нулю, суммарная скидка не увеличена.",
      "expect": [
        {
          "match": {
            "event": "APP.DISCOUNT",
            "detail.scenario": "member_with_sale10",
            "detail.member": true,
            "detail.coupon_active": true,
            "detail.coupon": "SALE10",
            "detail.subtotal": 1005,
            "detail.discount": 100,
            "detail.source": "COUPON",
            "detail.member_applied": false,
            "detail.coupon_applied": true,
            "detail.stacked": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.DISCOUNT",
            "detail.scenario": "member_with_sale10",
            "detail.discount": {"ne": 100}
          }
        },
        {
          "none": {
            "event": "APP.DISCOUNT",
            "detail.scenario": "member_with_sale10",
            "detail.member_applied": true
          }
        }
      ]
    },
    {
      "id": "C7",
      "text": "Недействующий купон не лишает участника скидки 5 %",
      "check": "test",
      "why_check": "С OTHER у участника нет действующего купона, поэтому лог показывает скидку MEMBER 50 и отсутствие купонной скидки.",
      "expect": [
        {
          "match": {
            "event": "APP.DISCOUNT",
            "detail.scenario": "member_with_invalid_coupon",
            "detail.member": true,
            "detail.coupon_present": true,
            "detail.coupon": "OTHER",
            "detail.coupon_active": false,
            "detail.subtotal": 1000,
            "detail.discount": 50,
            "detail.source": "MEMBER",
            "detail.member_applied": true,
            "detail.coupon_applied": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.DISCOUNT",
            "detail.scenario": "member_with_invalid_coupon",
            "detail.discount": {"ne": 50}
          }
        }
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C8",
      "text": "Для непустой корзины с суммой после скидки меньше 3000 доставка стоит 300",
      "check": "test",
      "why_check": "При post_discount = 2999 записана доставка 300; общий запрет отсекает любой иной размер доставки для непустых заказов ниже порога.",
      "expect": [
        {
          "match": {
            "event": "APP.SHIPPING",
            "detail.scenario": "shipping_below_threshold",
            "detail.empty": false,
            "detail.post_discount": 2999,
            "detail.shipping": 300
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.SHIPPING",
            "detail.empty": false,
            "detail.post_discount": {"lt": 3000},
            "detail.shipping": {"ne": 300}
          }
        }
      ]
    },
    {
      "id": "C9",
      "text": "Для непустой корзины с суммой после скидки 3000 или больше доставка бесплатна",
      "check": "test",
      "why_check": "Проверено точное граничное значение 3000 и значение выше него; обе записи имеют доставку 0, а общий запрет исключает платную доставку на всём диапазоне >= 3000.",
      "expect": [
        {
          "match": {
            "event": "APP.SHIPPING",
            "detail.scenario": "shipping_exact_threshold",
            "detail.empty": false,
            "detail.post_discount": 3000,
            "detail.shipping": 0
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.SHIPPING",
            "detail.scenario": "shipping_above_threshold",
            "detail.empty": false,
            "detail.post_discount": 4500,
            "detail.shipping": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.SHIPPING",
            "detail.empty": false,
            "detail.post_discount": {"gte": 3000},
            "detail.shipping": {"ne": 0}
          }
        }
      ]
    },
    {
      "id": "C10",
      "text": "За пустую корзину доставка не берётся",
      "check": "test",
      "why_check": "Запись для пустой корзины имеет shipping = 0, а общий запрет исключает ненулевую доставку при empty = true.",
      "expect": [
        {
          "match": {
            "event": "APP.SHIPPING",
            "detail.scenario": "shipping_empty_cart",
            "detail.empty": true,
            "detail.post_discount": 0,
            "detail.shipping": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.SHIPPING",
            "detail.empty": true,
            "detail.shipping": {"ne": 0}
          }
        }
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C11",
      "text": "Total равен subtotal минус discount плюс shipping",
      "check": "test",
      "why_check": "В записи APP.TOTAL одновременно присутствуют все компоненты и balance_delta = total - (subtotal - discount + shipping); для базового примера delta равна 0 и total равна 1200.",
      "expect": [
        {
          "match": {
            "event": "APP.TOTAL",
            "detail.scenario": "total_basic",
            "detail.subtotal": 1000,
            "detail.discount": 100,
            "detail.shipping": 300,
            "detail.total": 1200,
            "detail.balance_delta": 0
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.TOTAL",
            "detail.scenario": "total_free_shipping",
            "detail.subtotal": 4500,
            "detail.discount": 450,
            "detail.shipping": 0,
            "detail.total": 4050,
            "detail.balance_delta": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.TOTAL",
            "detail.scenario": "total_basic",
            "detail.total": {"ne": 1200}
          }
        },
        {
          "none": {
            "event": "APP.TOTAL",
            "detail.balance_delta": {"ne": 0}
          }
        }
      ]
    }
  ]
}
>>>

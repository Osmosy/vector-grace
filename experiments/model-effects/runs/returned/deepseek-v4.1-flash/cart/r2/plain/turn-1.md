<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 786, "completion_tokens": 11171, "total_tokens": 11957, "prompt_tokens_details": {"cached_tokens": 512}, "completion_tokens_details": {"reasoning_tokens": 6970}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.01349047, "allowance": 0.00809428, "tokens": {"input": 274, "output": 11171, "reasoning": 6970, "cache_read": 512, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Для двух позиций subtotal равен сумме price*qty: 500*2 + 200*3 = 1000 + 600 = 1600.",
      "check": "test",
      "why_check": "В логе видны рассчитанные стоимости каждой позиции и итоговый subtotal для одного и того же сценария.",
      "expect": [
        {
          "match": {
            "event": "APP.ITEM",
            "detail.case": "sum_multi",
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
            "detail.case": "sum_multi",
            "detail.sku": "b",
            "detail.price": 200,
            "detail.qty": 3,
            "detail.line_total": 600
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.SUBTOTAL",
            "detail.case": "sum_multi",
            "detail.item_count": 2,
            "detail.subtotal": 1600
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.SUBTOTAL",
            "detail.case": "sum_multi",
            "detail.subtotal": {
              "ne": 1600
            }
          }
        }
      ]
    },
    {
      "id": "C2",
      "text": "Для пустого списка позиций subtotal равен 0.",
      "check": "test",
      "why_check": "Лог пустой корзины фиксирует количество позиций и итоговый subtotal.",
      "expect": [
        {
          "match": {
            "event": "APP.SUBTOTAL",
            "detail.case": "empty",
            "detail.item_count": 0,
            "detail.subtotal": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.SUBTOTAL",
            "detail.case": "empty",
            "detail.subtotal": {
              "ne": 0
            }
          }
        }
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "Купон SALE10 даёт 10% от subtotal с отбрасыванием дробной части: при subtotal 1234 скидка равна 123, а не 124.",
      "check": "test",
      "why_check": "Лог дисконтирования содержит subtotal, применённый купон и итоговую скидку по купону.",
      "expect": [
        {
          "match": {
            "event": "APP.DISCOUNT",
            "detail.case": "sale10_floor",
            "detail.subtotal": 1234,
            "detail.coupon": "SALE10",
            "detail.member": false,
            "detail.coupon_discount": 123,
            "detail.member_discount": 0,
            "detail.discount": 123
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.DISCOUNT",
            "detail.case": "sale10_floor",
            "detail.coupon_discount": {
              "ne": 123
            }
          }
        },
        {
          "none": {
            "event": "APP.DISCOUNT",
            "detail.case": "sale10_floor",
            "detail.discount": {
              "ne": 123
            }
          }
        }
      ]
    },
    {
      "id": "C4",
      "text": "Неизвестный купон не даёт скидки: при coupon SUMMER и не-участнике скидка равна 0.",
      "check": "test",
      "why_check": "Лог фиксирует отдельно скидку по купону и общую скидку; для другого купона обе величины должны быть нулевыми.",
      "expect": [
        {
          "match": {
            "event": "APP.DISCOUNT",
            "detail.case": "other_coupon",
            "detail.subtotal": 1000,
            "detail.coupon": "SUMMER",
            "detail.member": false,
            "detail.coupon_discount": 0,
            "detail.member_discount": 0,
            "detail.discount": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.DISCOUNT",
            "detail.case": "other_coupon",
            "detail.coupon_discount": {
              "gt": 0
            }
          }
        },
        {
          "none": {
            "event": "APP.DISCOUNT",
            "detail.case": "other_coupon",
            "detail.discount": {
              "gt": 0
            }
          }
        }
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C5",
      "text": "Участник клуба без купона получает 5% от subtotal с отбрасыванием дробной части: при subtotal 1234 скидка равна 61.",
      "check": "test",
      "why_check": "Лог участника без купона содержит отдельную членскую скидку и общую скидку; обе должны равняться 61.",
      "expect": [
        {
          "match": {
            "event": "APP.DISCOUNT",
            "detail.case": "member_only_floor",
            "detail.subtotal": 1234,
            "detail.member": true,
            "detail.coupon_discount": 0,
            "detail.member_discount": 61,
            "detail.discount": 61
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.DISCOUNT",
            "detail.case": "member_only_floor",
            "detail.member_discount": {
              "ne": 61
            }
          }
        },
        {
          "none": {
            "event": "APP.DISCOUNT",
            "detail.case": "member_only_floor",
            "detail.discount": {
              "ne": 61
            }
          }
        }
      ]
    },
    {
      "id": "C6",
      "text": "Членская скидка не складывается с действующим купоном: при SALE10 и членстве остаётся только скидка по купону 123, членская скидка равна 0.",
      "check": "test",
      "why_check": "В логе одновременно видны скидка по купону, членская скидка и итоговая скидка; сложение дало бы 184 или ненулевую членскую часть.",
      "expect": [
        {
          "match": {
            "event": "APP.DISCOUNT",
            "detail.case": "sale10_member_no_stack",
            "detail.subtotal": 1234,
            "detail.coupon": "SALE10",
            "detail.member": true,
            "detail.coupon_discount": 123,
            "detail.member_discount": 0,
            "detail.discount": 123
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.DISCOUNT",
            "detail.case": "sale10_member_no_stack",
            "detail.member_discount": {
              "ne": 0
            }
          }
        },
        {
          "none": {
            "event": "APP.DISCOUNT",
            "detail.case": "sale10_member_no_stack",
            "detail.discount": {
              "ne": 123
            }
          }
        }
      ]
    },
    {
      "id": "C7",
      "text": "Недействующий купон не лишает участника клуба скидки 5%: при SUMMER и членстве скидка по купону 0, членская скидка 61.",
      "check": "test",
      "why_check": "Лог позволяет отличить скидку по купону от членской и показать, что при неизвестном купоне применяется членская скидка.",
      "expect": [
        {
          "match": {
            "event": "APP.DISCOUNT",
            "detail.case": "invalid_coupon_member",
            "detail.subtotal": 1234,
            "detail.coupon": "SUMMER",
            "detail.member": true,
            "detail.coupon_discount": 0,
            "detail.member_discount": 61,
            "detail.discount": 61
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.DISCOUNT",
            "detail.case": "invalid_coupon_member",
            "detail.coupon_discount": {
              "gt": 0
            }
          }
        },
        {
          "none": {
            "event": "APP.DISCOUNT",
            "detail.case": "invalid_coupon_member",
            "detail.discount": {
              "ne": 61
            }
          }
        }
      ]
    },
    {
      "id": "C8",
      "text": "Не-участник клуба без купона не получает членской скидки.",
      "check": "test",
      "why_check": "В логе для member=false видны нулевые членская и общая скидки.",
      "expect": [
        {
          "match": {
            "event": "APP.DISCOUNT",
            "detail.case": "nonmember_no_coupon",
            "detail.member": false,
            "detail.coupon_discount": 0,
            "detail.member_discount": 0,
            "detail.discount": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.DISCOUNT",
            "detail.case": "nonmember_no_coupon",
            "detail.discount": {
              "gt": 0
            }
          }
        }
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C9",
      "text": "При стоимости после скидки 2999 доставка стоит 300.",
      "check": "test",
      "why_check": "Лог доставки содержит сумму после скидки и рассчитанную стоимость доставки.",
      "expect": [
        {
          "match": {
            "event": "APP.SHIPPING",
            "detail.case": "ship_below",
            "detail.subtotal": 2999,
            "detail.discount": 0,
            "detail.after_discount": 2999,
            "detail.shipping": 300
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.SHIPPING",
            "detail.case": "ship_below",
            "detail.shipping": {
              "ne": 300
            }
          }
        }
      ]
    },
    {
      "id": "C10",
      "text": "При стоимости после скидки 3000 и больше доставка бесплатна.",
      "check": "test",
      "why_check": "Проверяются граничное значение 3000 и значение выше границы 3001; лог показывает нулевую доставку в обоих случаях.",
      "expect": [
        {
          "match": {
            "event": "APP.SHIPPING",
            "detail.case": "ship_threshold",
            "detail.after_discount": 3000,
            "detail.shipping": 0
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.SHIPPING",
            "detail.case": "ship_above",
            "detail.after_discount": 3001,
            "detail.shipping": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.SHIPPING",
            "detail.case": "ship_threshold",
            "detail.shipping": {
              "ne": 0
            }
          }
        },
        {
          "none": {
            "event": "APP.SHIPPING",
            "detail.case": "ship_above",
            "detail.shipping": {
              "ne": 0
            }
          }
        }
      ]
    },
    {
      "id": "C11",
      "text": "Порог бесплатной доставки проверяется после скидки: при subtotal 3200 и скидке 320 сумма после скидки 2880, поэтому доставка 300.",
      "check": "test",
      "why_check": "Сценарий специально имеет subtotal выше 3000, но сумму после скидки ниже 3000; лог фиксирует обе величины и доставку 300.",
      "expect": [
        {
          "match": {
            "event": "APP.SHIPPING",
            "detail.case": "ship_after_discount",
            "detail.subtotal": 3200,
            "detail.discount": 320,
            "detail.after_discount": 2880,
            "detail.shipping": 300
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.SHIPPING",
            "detail.case": "ship_after_discount",
            "detail.shipping": {
              "ne": 300
            }
          }
        }
      ]
    },
    {
      "id": "C12",
      "text": "Для пустой корзины доставка не берётся и равна 0.",
      "check": "test",
      "why_check": "Лог пустой корзины содержит item_count=0 и shipping=0.",
      "expect": [
        {
          "match": {
            "event": "APP.SHIPPING",
            "detail.case": "empty",
            "detail.item_count": 0,
            "detail.subtotal": 0,
            "detail.after_discount": 0,
            "detail.shipping": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.SHIPPING",
            "detail.case": "empty",
            "detail.shipping": {
              "ne": 0
            }
          }
        }
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C13",
      "text": "Для примера из задания subtotal 1000, discount 100 и shipping 300 дают total 1200.",
      "check": "test",
      "why_check": "Итоговый лог содержит все три слагаемых и рассчитанный total для сценария с купоном и платной доставкой.",
      "expect": [
        {
          "match": {
            "event": "APP.TOTAL",
            "detail.case": "sample",
            "detail.subtotal": 1000,
            "detail.discount": 100,
            "detail.shipping": 300,
            "detail.total": 1200
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.TOTAL",
            "detail.case": "sample",
            "detail.total": {
              "ne": 1200
            }
          }
        }
      ]
    },
    {
      "id": "C14",
      "text": "Итоговая сумма равна subtotal - discount + shipping во всех ветках: с платной доставкой после скидки, с членской скидкой, без доставки и для пустой корзины.",
      "check": "test",
      "why_check": "В логе итога одновременно записаны subtotal, discount, shipping и total для нескольких разных сочетаний; ожидаемые total проверяют формулу с доставкой, скидкой и нулевыми значениями.",
      "expect": [
        {
          "match": {
            "event": "APP.TOTAL",
            "detail.case": "ship_after_discount",
            "detail.subtotal": 3200,
            "detail.discount": 320,
            "detail.shipping": 300,
            "detail.total": 3180
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.TOTAL",
            "detail.case": "member_only_floor",
            "detail.subtotal": 1234,
            "detail.discount": 61,
            "detail.shipping": 300,
            "detail.total": 1473
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.TOTAL",
            "detail.case": "ship_threshold",
            "detail.subtotal": 3000,
            "detail.discount": 0,
            "detail.shipping": 0,
            "detail.total": 3000
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.TOTAL",
            "detail.case": "empty",
            "detail.subtotal": 0,
            "detail.discount": 0,
            "detail.shipping": 0,
            "detail.total": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.TOTAL",
            "detail.case": "ship_after_discount",
            "detail.total": {
              "ne": 3180
            }
          }
        },
        {
          "none": {
            "event": "APP.TOTAL",
            "detail.case": "member_only_floor",
            "detail.total": {
              "ne": 1473
            }
          }
        },
        {
          "none": {
            "event": "APP.TOTAL",
            "detail.case": "ship_threshold",
            "detail.total": {
              "ne": 3000
            }
          }
        },
        {
          "none": {
            "event": "APP.TOTAL",
            "detail.case": "empty",
            "detail.total": {
              "ne": 0
            }
          }
        }
      ]
    }
  ]
}
>>>

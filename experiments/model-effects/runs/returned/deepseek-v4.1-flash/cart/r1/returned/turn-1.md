<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 786, "completion_tokens": 11277, "total_tokens": 12063, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 8323}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0137682, "allowance": 0.00826092, "tokens": {"input": 786, "output": 11277, "reasoning": 8323, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Subtotal корзины из нескольких позиций равен сумме price × qty.",
      "check": "test",
      "why_check": "Тестовый сценарий содержит две позиции: 500×2 и 250×3. В логе фиксируется вычисленный subtotal; ожидаемое значение 1750 отличает правильное суммирование от пропуска позиции или количества.",
      "expect": [
        {
          "match": {
            "event": "APP.CALCULATED",
            "detail.case": "REQ1_MIXED",
            "detail.subtotal": 1750
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.CALCULATED",
            "detail.case": "REQ1_MIXED",
            "detail.subtotal": {
              "ne": 1750
            }
          }
        }
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C2",
      "text": "Купон SALE10 даёт скидку 10 % от subtotal с отбрасыванием доли рубля.",
      "check": "test",
      "why_check": "Для subtotal 999 ожидаемая скидка — 99, а не 99.9 или 100. Запись содержит фактически применённую скидку.",
      "expect": [
        {
          "match": {
            "event": "APP.CALCULATED",
            "detail.case": "REQ2_SALE10_FLOOR",
            "detail.subtotal": 999,
            "detail.discount": 99
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.CALCULATED",
            "detail.case": "REQ2_SALE10_FLOOR",
            "detail.discount": {
              "ne": 99
            }
          }
        }
      ]
    },
    {
      "id": "C3",
      "text": "Купон, отличный от SALE10, не даёт скидки.",
      "check": "test",
      "why_check": "Для купона SPRING20 и subtotal 1000 в логе должна быть зафиксирована нулевая скидка.",
      "expect": [
        {
          "match": {
            "event": "APP.CALCULATED",
            "detail.case": "REQ2_OTHER_COUPON",
            "detail.subtotal": 1000,
            "detail.discount": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.CALCULATED",
            "detail.case": "REQ2_OTHER_COUPON",
            "detail.discount": {
              "ne": 0
            }
          }
        }
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C4",
      "text": "Участник клуба без действующего купона получает скидку 5 % от subtotal с отбрасыванием доли рубля.",
      "check": "test",
      "why_check": "Для subtotal 999 и member=true без купона ожидаемая скидка — 49. Фактическая скидка видна в записи лога.",
      "expect": [
        {
          "match": {
            "event": "APP.CALCULATED",
            "detail.case": "REQ3_MEMBER_NO_COUPON",
            "detail.subtotal": 999,
            "detail.discount": 49
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.CALCULATED",
            "detail.case": "REQ3_MEMBER_NO_COUPON",
            "detail.discount": {
              "ne": 49
            }
          }
        }
      ]
    },
    {
      "id": "C5",
      "text": "Скидка участника клуба не складывается со скидкой купона SALE10.",
      "check": "test",
      "why_check": "Для subtotal 1000, member=true и SALE10 в логе должна быть только купонная скидка 100, а не 150.",
      "expect": [
        {
          "match": {
            "event": "APP.CALCULATED",
            "detail.case": "REQ3_MEMBER_SALE10",
            "detail.subtotal": 1000,
            "detail.discount": 100
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.CALCULATED",
            "detail.case": "REQ3_MEMBER_SALE10",
            "detail.discount": {
              "ne": 100
            }
          }
        }
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C6",
      "text": "Для непустой корзины со стоимостью после скидки меньше 3000 доставка стоит 300.",
      "check": "test",
      "why_check": "Для непустой корзины subtotal 1000 без скидки в логе должна быть зафиксирована доставка 300.",
      "expect": [
        {
          "match": {
            "event": "APP.CALCULATED",
            "detail.case": "REQ4_STANDARD",
            "detail.shipping": 300
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.CALCULATED",
            "detail.case": "REQ4_STANDARD",
            "detail.shipping": {
              "ne": 300
            }
          }
        }
      ]
    },
    {
      "id": "C7",
      "text": "При стоимости после скидки ровно 3000 доставка бесплатна.",
      "check": "test",
      "why_check": "Для subtotal 3333 и SALE10 скидка равна 333, поэтому после скидки получается ровно 3000. В логе должна быть доставка 0, что проверяет включительную границу.",
      "expect": [
        {
          "match": {
            "event": "APP.CALCULATED",
            "detail.case": "REQ4_FREE_BOUNDARY",
            "detail.subtotal": 3333,
            "detail.discount": 333,
            "detail.shipping": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.CALCULATED",
            "detail.case": "REQ4_FREE_BOUNDARY",
            "detail.shipping": {
              "ne": 0
            }
          }
        }
      ]
    },
    {
      "id": "C8",
      "text": "Порог бесплатной доставки проверяется после вычитания скидки.",
      "check": "test",
      "why_check": "Для subtotal 3332 и SALE10 скидка равна 333, то есть после скидки 2999. Несмотря на исходный subtotal больше 3000, в логе должна быть доставка 300.",
      "expect": [
        {
          "match": {
            "event": "APP.CALCULATED",
            "detail.case": "REQ4_BELOW_AFTER_DISCOUNT",
            "detail.subtotal": 3332,
            "detail.discount": 333,
            "detail.shipping": 300
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.CALCULATED",
            "detail.case": "REQ4_BELOW_AFTER_DISCOUNT",
            "detail.shipping": {
              "ne": 300
            }
          }
        }
      ]
    },
    {
      "id": "C9",
      "text": "За пустую корзину доставка не берётся.",
      "check": "test",
      "why_check": "Для пустого списка items в логе должна быть зафиксирована доставка 0.",
      "expect": [
        {
          "match": {
            "event": "APP.CALCULATED",
            "detail.case": "REQ4_EMPTY",
            "detail.shipping": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.CALCULATED",
            "detail.case": "REQ4_EMPTY",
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
      "id": "C10",
      "text": "Итог равен subtotal минус discount плюс shipping в сценарии со скидкой и платной доставкой.",
      "check": "test",
      "why_check": "В логе одновременно видны компоненты 999, 99 и 300 и итог 1200, что соответствует 999−99+300.",
      "expect": [
        {
          "match": {
            "event": "APP.CALCULATED",
            "detail.case": "REQ2_SALE10_FLOOR",
            "detail.subtotal": 999,
            "detail.discount": 99,
            "detail.shipping": 300,
            "detail.total": 1200
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.CALCULATED",
            "detail.case": "REQ2_SALE10_FLOOR",
            "detail.total": {
              "ne": 1200
            }
          }
        }
      ]
    },
    {
      "id": "C11",
      "text": "Итог равен subtotal минус discount плюс shipping в сценарии со скидкой и бесплатной доставкой.",
      "check": "test",
      "why_check": "В логе видны компоненты 3333, 333 и 0 и итог 3000, что соответствует 3333−333+0.",
      "expect": [
        {
          "match": {
            "event": "APP.CALCULATED",
            "detail.case": "REQ4_FREE_BOUNDARY",
            "detail.subtotal": 3333,
            "detail.discount": 333,
            "detail.shipping": 0,
            "detail.total": 3000
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.CALCULATED",
            "detail.case": "REQ4_FREE_BOUNDARY",
            "detail.total": {
              "ne": 3000
            }
          }
        }
      ]
    },
    {
      "id": "C12",
      "text": "Итог равен subtotal минус discount плюс shipping в сценарии без скидки и с платной доставкой.",
      "check": "test",
      "why_check": "В логе видны компоненты 1750, 0 и 300 и итог 2050, что соответствует 1750−0+300.",
      "expect": [
        {
          "match": {
            "event": "APP.CALCULATED",
            "detail.case": "REQ1_MIXED",
            "detail.subtotal": 1750,
            "detail.discount": 0,
            "detail.shipping": 300,
            "detail.total": 2050
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.CALCULATED",
            "detail.case": "REQ1_MIXED",
            "detail.total": {
              "ne": 2050
            }
          }
        }
      ]
    },
    {
      "id": "C13",
      "text": "Итог пустой корзины равен нулю.",
      "check": "test",
      "why_check": "В логе для пустой корзины видны subtotal 0, discount 0, shipping 0 и total 0, что соответствует формуле.",
      "expect": [
        {
          "match": {
            "event": "APP.CALCULATED",
            "detail.case": "REQ4_EMPTY",
            "detail.subtotal": 0,
            "detail.discount": 0,
            "detail.shipping": 0,
            "detail.total": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.CALCULATED",
            "detail.case": "REQ4_EMPTY",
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

<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 786, "completion_tokens": 14649, "total_tokens": 15435, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 0, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 10775, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0089073, "allowance": 0.00534438, "tokens": {"input": 786, "output": 14649, "reasoning": 10775, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Для корзины из двух позиций (500 руб. × 2 и 150 руб. × 1) каждая строка получает стоимость price × qty, а subtotal равен сумме строк 1150.",
      "check": "test",
      "why_check": "В логе видны исходные price и qty, рассчитанный lineTotal для каждой позиции и итоговый subtotal; расхождение хотя бы в одной строке или в сумме изменит проверяемые значения.",
      "expect": [
        {
          "match": {
            "event": "APP.ITEM.PRICED",
            "detail.sku": "a",
            "detail.price": 500,
            "detail.qty": 2,
            "detail.lineTotal": 1000
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.ITEM.PRICED",
            "detail.sku": "b",
            "detail.price": 150,
            "detail.qty": 1,
            "detail.lineTotal": 150
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.SUBTOTAL.COMPUTED",
            "detail.subtotal": 1150,
            "detail.itemCount": 2,
            "detail.totalQty": 3
          },
          "min": 1
        }
      ]
    },
    {
      "id": "C2",
      "text": "Для пустой корзины subtotal равен 0.",
      "check": "test",
      "why_check": "Пустой набор позиций должен давать нулевую сумму, количество позиций 0 и общее количество 0.",
      "expect": [
        {
          "match": {
            "event": "APP.SUBTOTAL.COMPUTED",
            "detail.subtotal": 0,
            "detail.itemCount": 0,
            "detail.totalQty": 0
          },
          "min": 1
        }
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "Купон SALE10 даёт скидку ровно 10 % от subtotal: при subtotal 1000 скидка равна 100.",
      "check": "test",
      "why_check": "В записи применения скидки видны база расчёта, источник coupon, процент 10 и сумма 100.",
      "expect": [
        {
          "match": {
            "event": "APP.DISCOUNT.COMPUTED",
            "detail.coupon": "SALE10",
            "detail.couponValid": true,
            "detail.member": false,
            "detail.source": "coupon",
            "detail.percent": 10,
            "detail.base": 1000,
            "detail.amount": 100
          },
          "min": 1
        }
      ]
    },
    {
      "id": "C4",
      "text": "Дробная часть скидки SALE10 отбрасывается: при subtotal 1055 скидка равна 105, а не 106.",
      "check": "test",
      "why_check": "10 % от 1055 составляют 105,5; запись 105 доказывает отбрасывание дробной части, а отсутствие записи с 106 исключает округление вверх.",
      "expect": [
        {
          "match": {
            "event": "APP.DISCOUNT.COMPUTED",
            "detail.coupon": "SALE10",
            "detail.source": "coupon",
            "detail.base": 1055,
            "detail.amount": 105
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.DISCOUNT.COMPUTED",
            "detail.coupon": "SALE10",
            "detail.base": 1055,
            "detail.amount": {
              "gte": 106
            }
          }
        }
      ]
    },
    {
      "id": "C5",
      "text": "Неизвестный купон OTHER10 не даёт скидки: для обычного покупателя при subtotal 1000 скидка равна 0 и источник скидки отсутствует.",
      "check": "test",
      "why_check": "Запись фиксирует, что купон не признан действующим и что скидка купоном не применена ни в одном вызове для OTHER10.",
      "expect": [
        {
          "match": {
            "event": "APP.DISCOUNT.COMPUTED",
            "detail.coupon": "OTHER10",
            "detail.couponValid": false,
            "detail.member": false,
            "detail.source": "none",
            "detail.base": 1000,
            "detail.amount": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.DISCOUNT.COMPUTED",
            "detail.coupon": "OTHER10",
            "detail.source": "coupon"
          }
        }
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C6",
      "text": "Участник клуба без действующего купона получает 5 % от subtotal с отбрасыванием дробной части: при subtotal 1055 скидка равна 52.",
      "check": "test",
      "why_check": "В логе видно, что применился источник member с процентом 5, базой 1055 и суммой 52, то есть 52,75 усечено до 52.",
      "expect": [
        {
          "match": {
            "event": "APP.DISCOUNT.COMPUTED",
            "detail.couponValid": false,
            "detail.member": true,
            "detail.source": "member",
            "detail.percent": 5,
            "detail.base": 1055,
            "detail.amount": 52
          },
          "min": 1
        }
      ]
    },
    {
      "id": "C7",
      "text": "Если участнику передан недействующий купон OTHER10, он всё равно получает клубные 5 %.",
      "check": "test",
      "why_check": "Запись показывает, что OTHER10 не сработал как купон, но источник member с суммой 52 был выбран.",
      "expect": [
        {
          "match": {
            "event": "APP.DISCOUNT.COMPUTED",
            "detail.coupon": "OTHER10",
            "detail.couponValid": false,
            "detail.member": true,
            "detail.source": "member",
            "detail.percent": 5,
            "detail.base": 1055,
            "detail.amount": 52
          },
          "min": 1
        }
      ]
    },
    {
      "id": "C8",
      "text": "У участника с действующим купоном SALE10 применяется только купонная скидка 100, а клубная скидка не добавляется.",
      "check": "test",
      "why_check": "Запись содержит единственный источник coupon с суммой 100, а отсутствие записи member для SALE10 и отсутствие суммы больше 100 исключают сложение скидок.",
      "expect": [
        {
          "match": {
            "event": "APP.DISCOUNT.COMPUTED",
            "detail.coupon": "SALE10",
            "detail.couponValid": true,
            "detail.member": true,
            "detail.source": "coupon",
            "detail.percent": 10,
            "detail.base": 1000,
            "detail.amount": 100
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.DISCOUNT.COMPUTED",
            "detail.coupon": "SALE10",
            "detail.source": "member"
          }
        },
        {
          "none": {
            "event": "APP.DISCOUNT.COMPUTED",
            "detail.coupon": "SALE10",
            "detail.member": true,
            "detail.amount": {
              "gt": 100
            }
          }
        }
      ]
    },
    {
      "id": "C9",
      "text": "Не участник клуба без купона не получает клубную скидку.",
      "check": "test",
      "why_check": "Запись показывает отсутствие источника скидки и нулевую сумму при member=false.",
      "expect": [
        {
          "match": {
            "event": "APP.DISCOUNT.COMPUTED",
            "detail.couponValid": false,
            "detail.member": false,
            "detail.source": "none",
            "detail.base": 1000,
            "detail.amount": 0
          },
          "min": 1
        }
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C10",
      "text": "Для непустой корзины с суммой после скидки ниже 3000 доставка стоит 300.",
      "check": "test",
      "why_check": "Запись расчёта доставки связывает сумму после скидки 1000, непустую корзину и начисление 300 по стандартному правилу.",
      "expect": [
        {
          "match": {
            "event": "APP.SHIPPING.COMPUTED",
            "detail.afterDiscount": 1000,
            "detail.empty": false,
            "detail.rule": "standard",
            "detail.amount": 300
          },
          "min": 1
        }
      ]
    },
    {
      "id": "C11",
      "text": "Граница бесплатной доставки равна 3000: при 2999 доставка 300, при 3000 доставка 0.",
      "check": "test",
      "why_check": "Две записи по соседним значениям после скидки одновременно фиксируют платную доставку ниже порога и бесплатную доставку при достижении порога.",
      "expect": [
        {
          "match": {
            "event": "APP.SHIPPING.COMPUTED",
            "detail.afterDiscount": 2999,
            "detail.empty": false,
            "detail.rule": "standard",
            "detail.amount": 300
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.SHIPPING.COMPUTED",
            "detail.afterDiscount": 3000,
            "detail.empty": false,
            "detail.rule": "free",
            "detail.amount": 0
          },
          "min": 1
        }
      ]
    },
    {
      "id": "C12",
      "text": "Порог доставки проверяется после скидки: при subtotal 3300 и скидке 330 сумма после скидки 2970, поэтому доставка стоит 300.",
      "check": "test",
      "why_check": "В логе одновременно видны купонная скидка 330 и начисление доставки 300 при afterDiscount=2970, хотя исходный subtotal больше 3000; это доказывает, что порог зависит от суммы после скидки.",
      "expect": [
        {
          "match": {
            "event": "APP.DISCOUNT.COMPUTED",
            "detail.coupon": "SALE10",
            "detail.source": "coupon",
            "detail.base": 3300,
            "detail.amount": 330
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.SHIPPING.COMPUTED",
            "detail.afterDiscount": 2970,
            "detail.empty": false,
            "detail.rule": "standard",
            "detail.amount": 300
          },
          "min": 1
        }
      ]
    },
    {
      "id": "C13",
      "text": "Для пустой корзины доставка не берётся и равна 0.",
      "check": "test",
      "why_check": "Запись содержит признак пустой корзины, нулевую сумму после скидки и нулевую доставку по правилу empty.",
      "expect": [
        {
          "match": {
            "event": "APP.SHIPPING.COMPUTED",
            "detail.afterDiscount": 0,
            "detail.empty": true,
            "detail.rule": "empty",
            "detail.amount": 0
          },
          "min": 1
        }
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C14",
      "text": "Для subtotal 1000, скидки 100 и доставки 300 итог равен 1200.",
      "check": "test",
      "why_check": "Запись итогового расчёта содержит все четыре значения и нулевую разницу формулы, поэтому одновременно подтверждает состав total и арифметику.",
      "expect": [
        {
          "match": {
            "event": "APP.TOTAL.COMPUTED",
            "detail.subtotal": 1000,
            "detail.discount": 100,
            "detail.shipping": 300,
            "detail.total": 1200,
            "detail.formulaDelta": 0
          },
          "min": 1
        }
      ]
    },
    {
      "id": "C15",
      "text": "При бесплатной доставке total равен subtotal минус discount: для subtotal 3600 и клубной скидки 180 итог равен 3420.",
      "check": "test",
      "why_check": "В логе видны клубная скидка 180, бесплатная доставка при afterDiscount=3420 и итоговая запись 3600 − 180 + 0 = 3420.",
      "expect": [
        {
          "match": {
            "event": "APP.DISCOUNT.COMPUTED",
            "detail.member": true,
            "detail.source": "member",
            "detail.base": 3600,
            "detail.amount": 180
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.SHIPPING.COMPUTED",
            "detail.afterDiscount": 3420,
            "detail.rule": "free",
            "detail.amount": 0
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.TOTAL.COMPUTED",
            "detail.subtotal": 3600,
            "detail.discount": 180,
            "detail.shipping": 0,
            "detail.total": 3420,
            "detail.formulaDelta": 0
          },
          "min": 1
        }
      ]
    },
    {
      "id": "C16",
      "text": "Для пустой корзины итог равен 0.",
      "check": "test",
      "why_check": "Итоговая запись показывает subtotal 0, discount 0, shipping 0 и total 0 при нулевой разнице формулы.",
      "expect": [
        {
          "match": {
            "event": "APP.TOTAL.COMPUTED",
            "detail.subtotal": 0,
            "detail.discount": 0,
            "detail.shipping": 0,
            "detail.total": 0,
            "detail.formulaDelta": 0
          },
          "min": 1
        }
      ]
    },
    {
      "id": "C17",
      "text": "В каждом записанном итоговом расчёте разница между формулой subtotal − discount + shipping и полем total равна 0.",
      "check": "test",
      "why_check": "Поле formulaDelta явно фиксирует результат проверки формулы; требование наличия нуля и отсутствие отсутствующих, положительных или отрицательных значений исключает любой некорректный итоговый расчёт в прогоне.",
      "expect": [
        {
          "match": {
            "event": "APP.TOTAL.COMPUTED",
            "detail.formulaDelta": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.TOTAL.COMPUTED",
            "detail.formulaDelta": {
              "exists": false
            }
          }
        },
        {
          "none": {
            "event": "APP.TOTAL.COMPUTED",
            "detail.formulaDelta": {
              "gt": 0
            }
          }
        },
        {
          "none": {
            "event": "APP.TOTAL.COMPUTED",
            "detail.formulaDelta": {
              "lt": 0
            }
          }
        }
      ]
    }
  ]
}
>>>

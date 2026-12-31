<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 786, "completion_tokens": 11996, "total_tokens": 12782, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 0, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 9144, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.014631, "allowance": 0.0087786, "tokens": {"input": 786, "output": 11996, "reasoning": 9144, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Сумма корзины считается по всем товарным строкам как сумма price × qty, а не только по ценам.",
      "check": "test",
      "why_check": "Событие APP.SUBTOTAL содержит итоговую сумму, число товаров и суммарное количество, а флаг sum_of_lines_ok подтверждает, что subtotal равен сумме line_total. События APP.ITEM содержат проверенный line_total каждой строки.",
      "expect": [
        {
          "match": {
            "event": "APP.SUBTOTAL",
            "detail.sum_of_lines_ok": true,
            "detail.subtotal": {"exists": true},
            "detail.item_count": {"exists": true},
            "detail.total_qty": {"exists": true}
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.SUBTOTAL",
            "detail.sum_of_lines_ok": false
          }
        },
        {
          "none": {
            "event": "APP.SUBTOTAL",
            "detail.subtotal": {"lt": 0}
          }
        },
        {
          "none": {
            "event": "APP.ITEM",
            "detail.line_total_ok": false
          }
        }
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C2",
      "text": "Для купона SALE10 применяется ставка 10 процентов от subtotal, дробная часть рубля отбрасывается, отрицательной скидки нет.",
      "check": "test",
      "why_check": "APP.COUPON фиксирует распознавание SALE10, ставку, рассчитанную скидку и результат проверки округления вниз. Запрещающие условия исключают неверную ставку и неверный расчёт.",
      "expect": [
        {
          "match": {
            "event": "APP.COUPON",
            "detail.coupon_rule_ok": true,
            "detail.is_sale10": {"exists": true},
            "detail.rate_percent": {"exists": true},
            "detail.coupon_discount": {"exists": true},
            "detail.discount_calculation_ok": true,
            "detail.floor_ok": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.COUPON",
            "detail.coupon_rule_ok": false
          }
        },
        {
          "none": {
            "event": "APP.COUPON",
            "detail.is_sale10": true,
            "detail.rate_percent": {"ne": 10}
          }
        },
        {
          "none": {
            "event": "APP.COUPON",
            "detail.is_sale10": true,
            "detail.discount_calculation_ok": false
          }
        },
        {
          "none": {
            "event": "APP.COUPON",
            "detail.floor_ok": false
          }
        },
        {
          "none": {
            "event": "APP.COUPON",
            "detail.is_sale10": true,
            "detail.coupon_discount": {"lt": 0}
          }
        }
      ]
    },
    {
      "id": "C3",
      "text": "Любой купон, отличный от SALE10, и отсутствие купона дают нулевую купонную скидку.",
      "check": "test",
      "why_check": "При is_sale10=false в логе фиксируется купонная скидка; запрет ненулевой скидки в этом случае доказывает, что другие купоны не действуют.",
      "expect": [
        {
          "none": {
            "event": "APP.COUPON",
            "detail.is_sale10": false,
            "detail.coupon_discount": {"gt": 0}
          }
        },
        {
          "none": {
            "event": "APP.COUPON",
            "detail.is_sale10": false,
            "detail.coupon_discount": {"lt": 0}
          }
        }
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C4",
      "text": "Участник клуба без действующего купона получает скидку 5 процентов от subtotal с отбрасыванием дробной части рубля.",
      "check": "test",
      "why_check": "APP.MEMBER связывает статус участника, наличие действующего купона, применяемость скидки, ставку и сумму скидки. Флаги подтверждают округление вниз и выполнение правила.",
      "expect": [
        {
          "match": {
            "event": "APP.MEMBER",
            "detail.member_rule_ok": true,
            "detail.member": {"exists": true},
            "detail.valid_coupon_present": {"exists": true},
            "detail.member_applies": {"exists": true},
            "detail.rate_percent": {"exists": true},
            "detail.member_discount": {"exists": true},
            "detail.floor_ok": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.MEMBER",
            "detail.member": true,
            "detail.valid_coupon_present": false,
            "detail.member_applies": false
          }
        },
        {
          "none": {
            "event": "APP.MEMBER",
            "detail.member": true,
            "detail.valid_coupon_present": false,
            "detail.rate_percent": {"ne": 5}
          }
        },
        {
          "none": {
            "event": "APP.MEMBER",
            "detail.member_rule_ok": false
          }
        },
        {
          "none": {
            "event": "APP.MEMBER",
            "detail.floor_ok": false
          }
        },
        {
          "none": {
            "event": "APP.MEMBER",
            "detail.member": true,
            "detail.valid_coupon_present": false,
            "detail.member_discount": {"lt": 0}
          }
        }
      ]
    },
    {
      "id": "C5",
      "text": "При действующем купоне клубная скидка не применяется и не суммируется с купонной.",
      "check": "test",
      "why_check": "При valid_coupon_present=true запрещены записи о применении клубной скидки, ненулевой ставке участника и ненулевой клубной скидке.",
      "expect": [
        {
          "none": {
            "event": "APP.MEMBER",
            "detail.valid_coupon_present": true,
            "detail.member_applies": true
          }
        },
        {
          "none": {
            "event": "APP.MEMBER",
            "detail.valid_coupon_present": true,
            "detail.member_discount": {"gt": 0}
          }
        },
        {
          "none": {
            "event": "APP.MEMBER",
            "detail.member": true,
            "detail.valid_coupon_present": true,
            "detail.rate_percent": {"gt": 0}
          }
        }
      ]
    },
    {
      "id": "C6",
      "text": "Участник, не входящий в клуб, клубную скидку не получает.",
      "check": "test",
      "why_check": "Для записей с member=false запрещены применение клубной скидки и положительная сумма скидки.",
      "expect": [
        {
          "none": {
            "event": "APP.MEMBER",
            "detail.member": false,
            "detail.member_applies": true
          }
        },
        {
          "none": {
            "event": "APP.MEMBER",
            "detail.member": false,
            "detail.member_discount": {"gt": 0}
          }
        }
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C7",
      "text": "Доставка рассчитывается по сумме после скидки с порогом 3000 рублей и принимает только допустимые значения.",
      "check": "test",
      "why_check": "APP.SHIPPING фиксирует сумму после скидки, порог, признак пустой корзины и итоговую доставку. Флаг shipping_rule_ok подтверждает выполнение правила, а запреты исключают значения вне допустимых.",
      "expect": [
        {
          "match": {
            "event": "APP.SHIPPING",
            "detail.shipping_rule_ok": true,
            "detail.empty_cart": {"exists": true},
            "detail.post_discount": {"exists": true},
            "detail.threshold": 3000,
            "detail.shipping": {"exists": true}
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.SHIPPING",
            "detail.shipping_rule_ok": false
          }
        },
        {
          "none": {
            "event": "APP.SHIPPING",
            "detail.shipping": {"lt": 0}
          }
        },
        {
          "none": {
            "event": "APP.SHIPPING",
            "detail.shipping": {"gt": 300}
          }
        }
      ]
    },
    {
      "id": "C8",
      "text": "Для непустой корзины с суммой после скидки меньше 3000 доставка равна 300 рублям.",
      "check": "test",
      "why_check": "Запрещена любая запись непустой корзины с post_discount < 3000, где shipping не равен 300.",
      "expect": [
        {
          "none": {
            "event": "APP.SHIPPING",
            "detail.empty_cart": false,
            "detail.post_discount": {"lt": 3000},
            "detail.shipping": {"ne": 300}
          }
        }
      ]
    },
    {
      "id": "C9",
      "text": "Если сумма после скидки равна 3000 или больше, доставка бесплатная.",
      "check": "test",
      "why_check": "Запрещена любая запись с post_discount >= 3000, где shipping не равен нулю.",
      "expect": [
        {
          "none": {
            "event": "APP.SHIPPING",
            "detail.post_discount": {"gte": 3000},
            "detail.shipping": {"ne": 0}
          }
        }
      ]
    },
    {
      "id": "C10",
      "text": "Для пустой корзины доставка не взимается.",
      "check": "test",
      "why_check": "Запрещена запись с empty_cart=true и ненулевой доставкой.",
      "expect": [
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
      "id": "C11",
      "text": "Итоговая сумма равна subtotal минус discount плюс shipping.",
      "check": "test",
      "why_check": "APP.TOTAL содержит все четыре компонента итогового расчёта, а флаг total_formula_ok подтверждает формулу. Запрещающие условия исключают ошибочный расчёт и отрицательный итог.",
      "expect": [
        {
          "match": {
            "event": "APP.TOTAL",
            "detail.total_formula_ok": true,
            "detail.subtotal": {"exists": true},
            "detail.discount": {"exists": true},
            "detail.shipping": {"exists": true},
            "detail.total": {"exists": true}
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.TOTAL",
            "detail.total_formula_ok": false
          }
        },
        {
          "none": {
            "event": "APP.TOTAL",
            "detail.total": {"lt": 0}
          }
        }
      ]
    }
  ]
}
>>>

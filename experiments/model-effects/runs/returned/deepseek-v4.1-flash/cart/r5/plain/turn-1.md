<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 786, "completion_tokens": 12626, "total_tokens": 13412, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 8916}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0076935, "allowance": 0.0046161, "tokens": {"input": 786, "output": 12626, "reasoning": 8916, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Для товаров a (цена 500, количество 2) и b (цена 5, количество 1) в логе видны суммы строк 1000 и 5, а subtotal корзины равен 1005.",
      "check": "test",
      "why_check": "События APP.ITEM фиксируют цену, количество и сумму каждой строки, а APP.CART — итоговый subtotal. Совпадение 1000 + 5 = 1005 доказывает, что количество учтено.",
      "expect": [
        {
          "match": {
            "event": "APP.ITEM",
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
            "detail.sku": "b",
            "detail.price": 5,
            "detail.qty": 1,
            "detail.line_total": 5
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.CART",
            "detail.item_count": 2,
            "detail.subtotal": 1005
          },
          "min": 1
        }
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C2",
      "text": "При subtotal 1005 и купоне SALE10 скидка равна 100, а не 101: дробная часть 100,5 отброшена.",
      "check": "test",
      "why_check": "В APP.CART зафиксированы subtotal, применённый купон, тип скидки и итоговая скидка. Значение 100 доказывает ставку 10 % с отбрасыванием доли рубля; запрет другого значения исключает округление вверх или иную ставку.",
      "expect": [
        {
          "match": {
            "event": "APP.CART",
            "detail.subtotal": 1005,
            "detail.coupon": "SALE10",
            "detail.member": false,
            "detail.discount_type": "COUPON",
            "detail.discount": 100
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.CART",
            "detail.subtotal": 1005,
            "detail.coupon": "SALE10",
            "detail.member": false,
            "detail.discount": {
              "ne": 100
            }
          }
        }
      ]
    },
    {
      "id": "C3",
      "text": "При subtotal 1000 и неизвестном купоне SAVE20 без членства скидка равна 0 и скидка купона не применяется.",
      "check": "test",
      "why_check": "APP.CART фиксирует купон SAVE20, итоговую скидку 0 и тип скидки NONE. Запрет ненулевой скидки для этого случая доказывает, что произвольный купон ничего не даёт.",
      "expect": [
        {
          "match": {
            "event": "APP.CART",
            "detail.subtotal": 1000,
            "detail.coupon": "SAVE20",
            "detail.member": false,
            "detail.discount": 0,
            "detail.discount_type": "NONE"
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.CART",
            "detail.subtotal": 1000,
            "detail.coupon": "SAVE20",
            "detail.member": false,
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
      "text": "Участник без купона при subtotal 1005 получает скидку 50: 5 % от 1005 с отбрасыванием 0,25 рубля.",
      "check": "test",
      "why_check": "APP.CART содержит признак member=true, отсутствие купона, тип скидки MEMBER и величину 50. Это доказывает ставку 5 % и отбрасывание доли рубля.",
      "expect": [
        {
          "match": {
            "event": "APP.CART",
            "detail.subtotal": 1005,
            "detail.coupon": null,
            "detail.member": true,
            "detail.discount_type": "MEMBER",
            "detail.discount": 50,
            "detail.after_discount": 955
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.CART",
            "detail.subtotal": 1005,
            "detail.coupon": null,
            "detail.member": true,
            "detail.discount": {
              "ne": 50
            }
          }
        }
      ]
    },
    {
      "id": "C5",
      "text": "Участник с купоном SALE10 при subtotal 1005 получает только купонную скидку 100; членская скидка не складывается.",
      "check": "test",
      "why_check": "APP.CART фиксирует member=true, купон SALE10, тип скидки COUPON и сумму 100. Отсутствие другой суммы для этого случая и отсутствие типа MEMBER доказывают, что 5 % не добавляются.",
      "expect": [
        {
          "match": {
            "event": "APP.CART",
            "detail.subtotal": 1005,
            "detail.coupon": "SALE10",
            "detail.member": true,
            "detail.discount_type": "COUPON",
            "detail.discount": 100,
            "detail.after_discount": 905
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.CART",
            "detail.subtotal": 1005,
            "detail.coupon": "SALE10",
            "detail.member": true,
            "detail.discount": {
              "ne": 100
            }
          }
        },
        {
          "none": {
            "event": "APP.CART",
            "detail.subtotal": 1005,
            "detail.coupon": "SALE10",
            "detail.member": true,
            "detail.discount_type": "MEMBER"
          }
        }
      ]
    },
    {
      "id": "C6",
      "text": "Участник с недействующим купоном SAVE20 при subtotal 1005 получает только членскую скидку 50.",
      "check": "test",
      "why_check": "APP.CART показывает member=true, купон SAVE20, тип MEMBER и скидку 50. Это подтверждает, что недействующий купон не считается активным и не складывается с членской скидкой.",
      "expect": [
        {
          "match": {
            "event": "APP.CART",
            "detail.subtotal": 1005,
            "detail.coupon": "SAVE20",
            "detail.member": true,
            "detail.discount_type": "MEMBER",
            "detail.discount": 50
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.CART",
            "detail.subtotal": 1005,
            "detail.coupon": "SAVE20",
            "detail.member": true,
            "detail.discount": {
              "ne": 50
            }
          }
        },
        {
          "none": {
            "event": "APP.CART",
            "detail.subtotal": 1005,
            "detail.coupon": "SAVE20",
            "detail.member": true,
            "detail.discount_type": "COUPON"
          }
        }
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C7",
      "text": "Если после скидки остаётся 905 (< 3000), доставка равна 300.",
      "check": "test",
      "why_check": "APP.CART фиксирует сумму после скидки 905 и shipping=300. Запрет иного значения shipping для этого случая подтверждает стандартную стоимость доставки.",
      "expect": [
        {
          "match": {
            "event": "APP.CART",
            "detail.subtotal": 1005,
            "detail.coupon": "SALE10",
            "detail.member": false,
            "detail.after_discount": 905,
            "detail.shipping": 300
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.CART",
            "detail.subtotal": 1005,
            "detail.coupon": "SALE10",
            "detail.member": false,
            "detail.after_discount": 905,
            "detail.shipping": {
              "ne": 300
            }
          }
        }
      ]
    },
    {
      "id": "C8",
      "text": "Если после скидки ровно 3000, доставка равна 0, включая граничное значение.",
      "check": "test",
      "why_check": "APP.CART фиксирует after_discount=3000 и shipping=0. Совпадение на границе доказывает условие «3000 или больше».",
      "expect": [
        {
          "match": {
            "event": "APP.CART",
            "detail.subtotal": 3000,
            "detail.coupon": null,
            "detail.member": false,
            "detail.after_discount": 3000,
            "detail.shipping": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.CART",
            "detail.subtotal": 3000,
            "detail.coupon": null,
            "detail.member": false,
            "detail.after_discount": 3000,
            "detail.shipping": {
              "ne": 0
            }
          }
        }
      ]
    },
    {
      "id": "C9",
      "text": "При subtotal 3000 и SALE10 сумма после скидки равна 2700, поэтому доставка стоит 300, а не 0.",
      "check": "test",
      "why_check": "APP.CART фиксирует after_discount=2700 и shipping=300. Это доказывает, что порог проверяется после скидки, а не по исходному subtotal.",
      "expect": [
        {
          "match": {
            "event": "APP.CART",
            "detail.subtotal": 3000,
            "detail.coupon": "SALE10",
            "detail.member": false,
            "detail.after_discount": 2700,
            "detail.shipping": 300
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.CART",
            "detail.subtotal": 3000,
            "detail.coupon": "SALE10",
            "detail.member": false,
            "detail.after_discount": 2700,
            "detail.shipping": {
              "ne": 300
            }
          }
        }
      ]
    },
    {
      "id": "C10",
      "text": "Для пустой корзины доставка равна 0.",
      "check": "test",
      "why_check": "APP.CART для пустой корзины фиксирует item_count=0, subtotal=0 и shipping=0. Запрет ненулевой доставки в этом случае доказывает отдельное правило для пустой корзины.",
      "expect": [
        {
          "match": {
            "event": "APP.CART",
            "detail.item_count": 0,
            "detail.subtotal": 0,
            "detail.coupon": null,
            "detail.member": false,
            "detail.shipping": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.CART",
            "detail.item_count": 0,
            "detail.subtotal": 0,
            "detail.coupon": null,
            "detail.member": false,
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
      "id": "C11",
      "text": "При subtotal 1005, скидке 100 и доставке 300 итоговая сумма равна 1205.",
      "check": "test",
      "why_check": "APP.CART содержит все четыре величины. 1005 - 100 + 300 = 1205, а запрет другого total для этого случая подтверждает формулу.",
      "expect": [
        {
          "match": {
            "event": "APP.CART",
            "detail.subtotal": 1005,
            "detail.coupon": "SALE10",
            "detail.member": false,
            "detail.discount": 100,
            "detail.shipping": 300,
            "detail.total": 1205
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.CART",
            "detail.subtotal": 1005,
            "detail.coupon": "SALE10",
            "detail.member": false,
            "detail.discount": 100,
            "detail.shipping": 300,
            "detail.total": {
              "ne": 1205
            }
          }
        }
      ]
    },
    {
      "id": "C12",
      "text": "При subtotal 3000, нулевой скидке и бесплатной доставке итоговая сумма равна 3000.",
      "check": "test",
      "why_check": "APP.CART фиксирует subtotal=3000, discount=0, shipping=0 и total=3000. Это проверяет формулу при нулевых слагаемых.",
      "expect": [
        {
          "match": {
            "event": "APP.CART",
            "detail.subtotal": 3000,
            "detail.coupon": null,
            "detail.member": false,
            "detail.discount": 0,
            "detail.shipping": 0,
            "detail.total": 3000
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.CART",
            "detail.subtotal": 3000,
            "detail.coupon": null,
            "detail.member": false,
            "detail.discount": 0,
            "detail.shipping": 0,
            "detail.total": {
              "ne": 3000
            }
          }
        }
      ]
    },
    {
      "id": "C13",
      "text": "Для пустой корзины total равен 0.",
      "check": "test",
      "why_check": "APP.CART фиксирует subtotal=0, discount=0, shipping=0 и total=0, что проверяет формулу на пустой корзине.",
      "expect": [
        {
          "match": {
            "event": "APP.CART",
            "detail.item_count": 0,
            "detail.coupon": null,
            "detail.member": false,
            "detail.subtotal": 0,
            "detail.discount": 0,
            "detail.shipping": 0,
            "detail.total": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.CART",
            "detail.item_count": 0,
            "detail.coupon": null,
            "detail.member": false,
            "detail.subtotal": 0,
            "detail.discount": 0,
            "detail.shipping": 0,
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

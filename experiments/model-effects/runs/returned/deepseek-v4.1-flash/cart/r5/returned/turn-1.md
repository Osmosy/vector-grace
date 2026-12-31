<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 786, "completion_tokens": 12025, "total_tokens": 12811, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 8661}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0073329, "allowance": 0.00439974, "tokens": {"input": 786, "output": 12025, "reasoning": 8661, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Для двух позиций a (price=500, qty=2) и b (price=150, qty=3) в логе видны line_total 1000 и 450, а subtotal корзины равен 1450.",
      "check": "test",
      "why_check": "События APP.LINE показывают вычисление price×qty по каждой строке, а APP.RESULT — сумму строк; запрет иных значений исключает подмену результата.",
      "expect": [
        {
          "match": {
            "event": "APP.LINE",
            "detail.case": "subtotal_two_lines",
            "detail.sku": "a",
            "detail.price": 500,
            "detail.qty": 2,
            "detail.line_total": 1000
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.LINE",
            "detail.case": "subtotal_two_lines",
            "detail.sku": "b",
            "detail.price": 150,
            "detail.qty": 3,
            "detail.line_total": 450
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.RESULT",
            "detail.case": "subtotal_two_lines",
            "detail.items_count": 2,
            "detail.subtotal": 1450
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.LINE",
            "detail.case": "subtotal_two_lines",
            "detail.sku": "a",
            "detail.line_total": {
              "ne": 1000
            }
          }
        },
        {
          "none": {
            "event": "APP.LINE",
            "detail.case": "subtotal_two_lines",
            "detail.sku": "b",
            "detail.line_total": {
              "ne": 450
            }
          }
        },
        {
          "none": {
            "event": "APP.RESULT",
            "detail.case": "subtotal_two_lines",
            "detail.subtotal": {
              "ne": 1450
            }
          }
        }
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C2",
      "text": "Для subtotal=999 с купоном SALE10 скидка равна 99, а не 100.",
      "check": "test",
      "why_check": "10% от 999 составляет 99,9; зафиксированная скидка 99 одновременно подтверждает ставку 10% и отбрасывание дробной части.",
      "expect": [
        {
          "match": {
            "event": "APP.RESULT",
            "detail.case": "sale10_floor",
            "detail.member": false,
            "detail.coupon": "SALE10",
            "detail.subtotal": 999,
            "detail.discount": 99
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.RESULT",
            "detail.case": "sale10_floor",
            "detail.discount": {
              "ne": 99
            }
          }
        }
      ]
    },
    {
      "id": "C3",
      "text": "Для subtotal=1000 с посторонним купоном WELCOME скидка равна 0.",
      "check": "test",
      "why_check": "В логе одновременно видны код купона и нулевая скидка; отсутствие положительной скидки подтверждает, что посторонний купон не действует.",
      "expect": [
        {
          "match": {
            "event": "APP.RESULT",
            "detail.case": "other_coupon_no_discount",
            "detail.member": false,
            "detail.coupon": "WELCOME",
            "detail.subtotal": 1000,
            "detail.discount": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.RESULT",
            "detail.case": "other_coupon_no_discount",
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
      "id": "C4",
      "text": "Участник без купона при subtotal=1010 получает скидку 50, а не 51.",
      "check": "test",
      "why_check": "5% от 1010 составляет 50,5; скидка 50 подтверждает ставку 5% и отбрасывание дробной части.",
      "expect": [
        {
          "match": {
            "event": "APP.RESULT",
            "detail.case": "member_no_coupon_floor",
            "detail.member": true,
            "detail.subtotal": 1010,
            "detail.discount": 50
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.RESULT",
            "detail.case": "member_no_coupon_floor",
            "detail.discount": {
              "ne": 50
            }
          }
        }
      ]
    },
    {
      "id": "C5",
      "text": "Участник с недействующим купоном WELCOME при subtotal=1000 получает клубную скидку 50.",
      "check": "test",
      "why_check": "Поскольку WELCOME не является действующим купоном, запись с member=true и скидкой 50 доказывает применение 5% к участнику.",
      "expect": [
        {
          "match": {
            "event": "APP.RESULT",
            "detail.case": "member_with_inactive_coupon",
            "detail.member": true,
            "detail.coupon": "WELCOME",
            "detail.subtotal": 1000,
            "detail.discount": 50
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.RESULT",
            "detail.case": "member_with_inactive_coupon",
            "detail.discount": {
              "ne": 50
            }
          }
        }
      ]
    },
    {
      "id": "C6",
      "text": "Участник с действующим SALE10 при subtotal=1000 получает скидку 100, а не 150.",
      "check": "test",
      "why_check": "Запись подтверждает, что при действующем купоне клубные 5% не добавляются к купонным 10%.",
      "expect": [
        {
          "match": {
            "event": "APP.RESULT",
            "detail.case": "member_with_sale10_no_stack",
            "detail.member": true,
            "detail.coupon": "SALE10",
            "detail.subtotal": 1000,
            "detail.discount": 100
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.RESULT",
            "detail.case": "member_with_sale10_no_stack",
            "detail.discount": {
              "ne": 100
            }
          }
        }
      ]
    },
    {
      "id": "C7",
      "text": "Не участник без купона при subtotal=1000 не получает скидку.",
      "check": "test",
      "why_check": "Нулевая скидка при member=false подтверждает, что клубные 5% не применяются ко всем покупателям.",
      "expect": [
        {
          "match": {
            "event": "APP.RESULT",
            "detail.case": "non_member_no_coupon",
            "detail.member": false,
            "detail.subtotal": 1000,
            "detail.discount": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.RESULT",
            "detail.case": "non_member_no_coupon",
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
      "id": "C8",
      "text": "При сумме после скидки 2999 доставка стоит 300.",
      "check": "test",
      "why_check": "Запись показывает границу ниже 3000 и ненулевую стоимость доставки.",
      "expect": [
        {
          "match": {
            "event": "APP.RESULT",
            "detail.case": "shipping_below_3000",
            "detail.subtotal": 2999,
            "detail.discount": 0,
            "detail.after_discount": 2999,
            "detail.shipping": 300
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.RESULT",
            "detail.case": "shipping_below_3000",
            "detail.shipping": {
              "ne": 300
            }
          }
        }
      ]
    },
    {
      "id": "C9",
      "text": "При сумме после скидки ровно 3000 доставка стоит 0.",
      "check": "test",
      "why_check": "Для subtotal=3333 и SALE10 скидка 333 даёт after_discount=3000; нулевая доставка подтверждает включительную границу порога.",
      "expect": [
        {
          "match": {
            "event": "APP.RESULT",
            "detail.case": "shipping_after_discount_exact_3000",
            "detail.member": false,
            "detail.coupon": "SALE10",
            "detail.subtotal": 3333,
            "detail.discount": 333,
            "detail.after_discount": 3000,
            "detail.shipping": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.RESULT",
            "detail.case": "shipping_after_discount_exact_3000",
            "detail.shipping": {
              "ne": 0
            }
          }
        }
      ]
    },
    {
      "id": "C10",
      "text": "Если subtotal=3100, но после скидки SALE10 остаётся 2790, доставка стоит 300.",
      "check": "test",
      "why_check": "Сумма до скидки выше 3000, но сумма после скидки ниже порога; начисление 300 доказывает, что порог проверяется именно после скидки.",
      "expect": [
        {
          "match": {
            "event": "APP.RESULT",
            "detail.case": "shipping_after_discount_below_3000",
            "detail.coupon": "SALE10",
            "detail.subtotal": 3100,
            "detail.discount": 310,
            "detail.after_discount": 2790,
            "detail.shipping": 300
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.RESULT",
            "detail.case": "shipping_after_discount_below_3000",
            "detail.shipping": {
              "ne": 300
            }
          }
        }
      ]
    },
    {
      "id": "C11",
      "text": "Для пустой корзины с нулём позиций доставка равна 0.",
      "check": "test",
      "why_check": "При items_count=0 и subtotal=0 запись показывает нулевую доставку, несмотря на сумму ниже обычного порога.",
      "expect": [
        {
          "match": {
            "event": "APP.RESULT",
            "detail.case": "empty_cart",
            "detail.items_count": 0,
            "detail.subtotal": 0,
            "detail.discount": 0,
            "detail.after_discount": 0,
            "detail.shipping": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.RESULT",
            "detail.case": "empty_cart",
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
      "id": "C12",
      "text": "При subtotal=1000, discount=100 и shipping=300 итог равен 1200.",
      "check": "test",
      "why_check": "В одной записи присутствуют все три ненулевых слагаемых формулы, поэтому 1200 можно получить только по формуле subtotal−discount+shipping.",
      "expect": [
        {
          "match": {
            "event": "APP.RESULT",
            "detail.case": "total_with_coupon_and_shipping",
            "detail.coupon": "SALE10",
            "detail.subtotal": 1000,
            "detail.discount": 100,
            "detail.shipping": 300,
            "detail.total": 1200
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.RESULT",
            "detail.case": "total_with_coupon_and_shipping",
            "detail.total": {
              "ne": 1200
            }
          }
        }
      ]
    },
    {
      "id": "C13",
      "text": "При subtotal=3333, discount=333 и shipping=0 итог равен 3000.",
      "check": "test",
      "why_check": "Вторая запись проверяет ту же формулу при нулевой доставке и ненулевой скидке.",
      "expect": [
        {
          "match": {
            "event": "APP.RESULT",
            "detail.case": "shipping_after_discount_exact_3000",
            "detail.subtotal": 3333,
            "detail.discount": 333,
            "detail.shipping": 0,
            "detail.total": 3000
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.RESULT",
            "detail.case": "shipping_after_discount_exact_3000",
            "detail.total": {
              "ne": 3000
            }
          }
        }
      ]
    }
  ]
}
>>>

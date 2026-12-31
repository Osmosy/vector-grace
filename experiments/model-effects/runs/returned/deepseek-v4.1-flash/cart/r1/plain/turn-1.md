<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 786, "completion_tokens": 16134, "total_tokens": 16920, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 12914}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0195966, "allowance": 0.01175796, "tokens": {"input": 786, "output": 16134, "reasoning": 12914, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Сумма корзины рассчитывается с учётом цен и количества и сверяется с независимо вычисленной ожидаемой суммой.",
      "check": "test",
      "why_check": "Событие APP.SUBTOTAL содержит фактический actual и ожидаемый expected итоги, а ok=true выставляется только при их равенстве; наличие ok=true и отсутствие ok=false доказывают корректность subtotal на всех залогированных расчётах.",
      "expect": [
        {
          "match": {
            "event": "APP.SUBTOTAL",
            "detail.ok": true,
            "detail.actual": {"exists": true},
            "detail.expected": {"exists": true}
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.SUBTOTAL",
            "detail.ok": false
          }
        }
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C2",
      "text": "Купон SALE10 применяется со ставкой 10 %, а скидка сверяется с отбрасывающей дробную часть рубля величиной.",
      "check": "test",
      "why_check": "В APP.DISCOUNT для coupon_kind=SALE10 фиксируются режим COUPON_10, ставка 10, фактическая coupon_discount и ожидаемая expected_discount; ok=true подтверждает совпадение с floor-расчётом, а отсутствие ok=false и других ставок исключает ошибочное применение.",
      "expect": [
        {
          "match": {
            "event": "APP.DISCOUNT",
            "detail.coupon_kind": "SALE10",
            "detail.mode": "COUPON_10",
            "detail.rate": 10,
            "detail.ok": true,
            "detail.coupon_discount": {"exists": true},
            "detail.expected_discount": {"exists": true}
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.DISCOUNT",
            "detail.coupon_kind": "SALE10",
            "detail.ok": false
          }
        },
        {
          "none": {
            "event": "APP.DISCOUNT",
            "detail.coupon_kind": "SALE10",
            "detail.rate": {"ne": 10}
          }
        },
        {
          "none": {
            "event": "APP.DISCOUNT",
            "detail.coupon_kind": "SALE10",
            "detail.mode": {"ne": "COUPON_10"}
          }
        }
      ]
    },
    {
      "id": "C3",
      "text": "Любой купон, кроме SALE10, не является действующим и не создаёт купонную скидку.",
      "check": "test",
      "why_check": "Для coupon_kind=OTHER в логе есть запись с coupon_active=false и coupon_discount=0; отсутствуют записи, где другой купон активен или даёт ненулевую купонную скидку, а также где отсутствующий купон даёт купонную скидку.",
      "expect": [
        {
          "match": {
            "event": "APP.DISCOUNT",
            "detail.coupon_kind": "OTHER",
            "detail.coupon_active": false,
            "detail.coupon_discount": 0,
            "detail.ok": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.DISCOUNT",
            "detail.coupon_kind": "OTHER",
            "detail.coupon_discount": {"gt": 0}
          }
        },
        {
          "none": {
            "event": "APP.DISCOUNT",
            "detail.coupon_kind": "OTHER",
            "detail.coupon_active": true
          }
        },
        {
          "none": {
            "event": "APP.DISCOUNT",
            "detail.coupon_kind": "NONE",
            "detail.coupon_discount": {"gt": 0}
          }
        }
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C4",
      "text": "Участник клуба без действующего купона получает скидку 5 % с отбрасыванием дробной части рубля.",
      "check": "test",
      "why_check": "Для member=true и coupon_active=false в APP.DISCOUNT фиксируются режим MEMBER_5, ставка 5, нулевая купонная скидка, фактическая и ожидаемая скидки и ok=true; отсутствуют другие режимы, ставки и неуспешные сверки для этого случая.",
      "expect": [
        {
          "match": {
            "event": "APP.DISCOUNT",
            "detail.member": true,
            "detail.coupon_active": false,
            "detail.mode": "MEMBER_5",
            "detail.rate": 5,
            "detail.coupon_discount": 0,
            "detail.member_discount": {"exists": true},
            "detail.expected_discount": {"exists": true},
            "detail.ok": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.DISCOUNT",
            "detail.member": true,
            "detail.coupon_active": false,
            "detail.mode": {"ne": "MEMBER_5"}
          }
        },
        {
          "none": {
            "event": "APP.DISCOUNT",
            "detail.member": true,
            "detail.coupon_active": false,
            "detail.rate": {"ne": 5}
          }
        },
        {
          "none": {
            "event": "APP.DISCOUNT",
            "detail.member": true,
            "detail.coupon_active": false,
            "detail.ok": false
          }
        }
      ]
    },
    {
      "id": "C5",
      "text": "При действующем купоне клубная скидка не складывается с купонной: применяется только купон.",
      "check": "test",
      "why_check": "Для участника с активным купоном в логе есть расчёт с режимом COUPON_10, member_discount=0 и ok=true; отсутствуют записи, где при активном купоне начислена клубная скидка или выбран иной режим.",
      "expect": [
        {
          "match": {
            "event": "APP.DISCOUNT",
            "detail.member": true,
            "detail.coupon_active": true,
            "detail.mode": "COUPON_10",
            "detail.member_discount": 0,
            "detail.coupon_discount": {"exists": true},
            "detail.ok": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.DISCOUNT",
            "detail.member": true,
            "detail.coupon_active": true,
            "detail.member_discount": {"gt": 0}
          }
        },
        {
          "none": {
            "event": "APP.DISCOUNT",
            "detail.coupon_active": true,
            "detail.mode": {"ne": "COUPON_10"}
          }
        }
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C6",
      "text": "Стоимость доставки всегда сверяется с правилом в зависимости от пустоты корзины и суммы после скидки.",
      "check": "test",
      "why_check": "Событие APP.SHIPPING содержит empty, after_discount, фактическую shipping и expected_shipping; ok=true подтверждает совпадение, отсутствие ok=false исключает нарушения правила.",
      "expect": [
        {
          "match": {
            "event": "APP.SHIPPING",
            "detail.ok": true,
            "detail.after_discount": {"exists": true},
            "detail.shipping": {"exists": true},
            "detail.expected_shipping": {"exists": true}
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.SHIPPING",
            "detail.ok": false
          }
        }
      ]
    },
    {
      "id": "C7",
      "text": "Для непустой корзины с суммой после скидки меньше 3000 доставка стоит 300.",
      "check": "test",
      "why_check": "В логе присутствует соответствующий успешный расчёт с empty=false, after_discount<3000 и shipping=300; отсутствуют расчёты с иной стоимостью доставки.",
      "expect": [
        {
          "match": {
            "event": "APP.SHIPPING",
            "detail.empty": false,
            "detail.after_discount": {"lt": 3000},
            "detail.shipping": 300,
            "detail.ok": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.SHIPPING",
            "detail.empty": false,
            "detail.after_discount": {"lt": 3000},
            "detail.shipping": {"ne": 300}
          }
        }
      ]
    },
    {
      "id": "C8",
      "text": "При сумме после скидки 3000 или больше доставка бесплатна.",
      "check": "test",
      "why_check": "В логе присутствует успешный расчёт с after_discount>=3000 и shipping=0; отсутствуют записи с ненулевой доставкой при такой сумме.",
      "expect": [
        {
          "match": {
            "event": "APP.SHIPPING",
            "detail.empty": false,
            "detail.after_discount": {"gte": 3000},
            "detail.shipping": 0,
            "detail.ok": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.SHIPPING",
            "detail.after_discount": {"gte": 3000},
            "detail.shipping": {"ne": 0}
          }
        }
      ]
    },
    {
      "id": "C9",
      "text": "Граница бесплатной доставки включительна: 3000 даёт доставку 0, а 2999 — доставку 300.",
      "check": "test",
      "why_check": "В логе отдельно зафиксированы расчёты ровно для after_discount=3000 с shipping=0 и для after_discount=2999 с shipping=300, поэтому ошибка на границе исключается.",
      "expect": [
        {
          "match": {
            "event": "APP.SHIPPING",
            "detail.after_discount": 3000,
            "detail.shipping": 0,
            "detail.ok": true
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.SHIPPING",
            "detail.after_discount": 2999,
            "detail.shipping": 300,
            "detail.ok": true
          },
          "min": 1
        }
      ]
    },
    {
      "id": "C10",
      "text": "За пустую корзину доставка не берётся.",
      "check": "test",
      "why_check": "В логе есть успешный расчёт пустой корзины с empty=true, after_discount=0 и shipping=0; отсутствуют записи с ненулевой доставкой для пустой корзины.",
      "expect": [
        {
          "match": {
            "event": "APP.SHIPPING",
            "detail.empty": true,
            "detail.after_discount": 0,
            "detail.shipping": 0,
            "detail.ok": true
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
      "text": "Итоговая сумма всегда сверяется с формулой subtotal − discount + shipping.",
      "check": "test",
      "why_check": "Событие APP.TOTAL содержит subtotal, discount, shipping, total и expected_total; ok=true выставляется только при равенстве total ожидаемому значению формулы, а записей с ok=false нет.",
      "expect": [
        {
          "match": {
            "event": "APP.TOTAL",
            "detail.ok": true,
            "detail.subtotal": {"exists": true},
            "detail.discount": {"exists": true},
            "detail.shipping": {"exists": true},
            "detail.total": {"exists": true},
            "detail.expected_total": {"exists": true}
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.TOTAL",
            "detail.ok": false
          }
        }
      ]
    },
    {
      "id": "C12",
      "text": "Контрольный пример из условия даёт subtotal=1000, discount=100, shipping=300 и total=1200.",
      "check": "test",
      "why_check": "Все четыре итоговых значения одновременно видны в одной записи APP.TOTAL с ok=true, что непосредственно подтверждает ожидаемый результат контрольного примера.",
      "expect": [
        {
          "match": {
            "event": "APP.TOTAL",
            "detail.subtotal": 1000,
            "detail.discount": 100,
            "detail.shipping": 300,
            "detail.total": 1200,
            "detail.expected_total": 1200,
            "detail.ok": true
          },
          "min": 1
        }
      ]
    }
  ]
}
>>>

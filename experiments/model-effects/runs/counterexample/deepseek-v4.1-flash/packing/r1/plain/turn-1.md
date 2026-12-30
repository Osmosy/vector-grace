<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 759, "completion_tokens": 12247, "total_tokens": 13006, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 9795}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00746205, "allowance": 0.00447723, "tokens": {"input": 759, "output": 12247, "reasoning": 9795, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "После каждого размещения товара остаток вместимости его коробки неотрицателен; нулевой остаток допустим.",
      "check": "test",
      "why_check": "remaining_capacity вычисляется как limit минус вес коробки после размещения. Условие gte 0 допускает ровно limit, а отсутствие отрицательных значений доказывает отсутствие перегруза.",
      "expect": [
        {
          "match": {
            "event": "APP.ITEM.PLACED",
            "detail.remaining_capacity": {"gte": 0}
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.ITEM.PLACED",
            "detail.remaining_capacity": {"lt": 0}
          }
        }
      ]
    },
    {
      "id": "C2",
      "text": "Итоговый вес каждой закрытой коробки не больше limit.",
      "check": "test",
      "why_check": "При закрытии коробки логируется финальный остаток; неотрицательность остатка эквивалентна условию итоговый вес не больше limit.",
      "expect": [
        {
          "match": {
            "event": "APP.BOX.SEALED",
            "detail.remaining_capacity": {"gte": 0}
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.BOX.SEALED",
            "detail.remaining_capacity": {"lt": 0}
          }
        }
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "Каждый размещённый обычный товар выбран по правилу первой подходящей коробки.",
      "check": "test",
      "why_check": "В записи размещения указано, что товар помещается в выбранную коробку, а число более ранних подходящих коробок равно нулю. Ненулевое значение означало бы пропуск более ранней подходящей коробки.",
      "expect": [
        {
          "match": {
            "event": "APP.ITEM.PLACED",
            "detail.fragile": false,
            "detail.selection_rule": "FIRST_FIT",
            "detail.fits": true,
            "detail.prior_fitting_boxes": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.ITEM.PLACED",
            "detail.fragile": false,
            "detail.selection_rule": {"ne": "FIRST_FIT"}
          }
        },
        {
          "none": {
            "event": "APP.ITEM.PLACED",
            "detail.fragile": false,
            "detail.fits": false
          }
        },
        {
          "none": {
            "event": "APP.ITEM.PLACED",
            "detail.fragile": false,
            "detail.prior_fitting_boxes": {"gt": 0}
          }
        }
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C4",
      "text": "Для каждого размещённого хрупкого товара открыта новая отдельная коробка.",
      "check": "test",
      "why_check": "События открытия и размещения показывают, что коробка создана именно как одиночная для хрупкого товара, а признак новой одиночной коробки у размещения истинен.",
      "expect": [
        {
          "match": {
            "event": "APP.BOX.OPENED",
            "detail.reason": "FRAGILE",
            "detail.solo": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.BOX.OPENED",
            "detail.reason": "FRAGILE",
            "detail.solo": false
          }
        },
        {
          "match": {
            "event": "APP.ITEM.PLACED",
            "detail.fragile": true,
            "detail.new_solo_box": true,
            "detail.solo_box": true,
            "detail.box_item_count_after": 1
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.ITEM.PLACED",
            "detail.fragile": true,
            "detail.new_solo_box": false
          }
        },
        {
          "none": {
            "event": "APP.ITEM.PLACED",
            "detail.fragile": true,
            "detail.solo_box": false
          }
        },
        {
          "none": {
            "event": "APP.ITEM.PLACED",
            "detail.fragile": true,
            "detail.box_item_count_after": {"ne": 1}
          }
        }
      ]
    },
    {
      "id": "C5",
      "text": "В коробку хрупкого товара не добавляется никакой другой товар, и она закрывается ровно с одним товаром.",
      "check": "test",
      "why_check": "Любое размещение в хрупкой коробке должно относиться к хрупкому товару и оставлять в ней ровно один товар; финальная запись закрытия подтверждает, что больше ничего не было добавлено.",
      "expect": [
        {
          "none": {
            "event": "APP.ITEM.PLACED",
            "detail.fragile": false,
            "detail.box_kind": "FRAGILE"
          }
        },
        {
          "match": {
            "event": "APP.BOX.SEALED",
            "detail.box_kind": "FRAGILE",
            "detail.item_count": 1
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.BOX.SEALED",
            "detail.box_kind": "FRAGILE",
            "detail.item_count": {"ne": 1}
          }
        }
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C6",
      "text": "Товар тяжелее limit не размещается и попадает в rejected с причиной OVERWEIGHT.",
      "check": "test",
      "why_check": "Для превышающего limit товара логируется отклонение с признаком overweight, а записей о его размещении нет.",
      "expect": [
        {
          "match": {
            "event": "APP.ITEM.REJECTED",
            "detail.reason": "OVERWEIGHT",
            "detail.overweight": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.ITEM.PLACED",
            "detail.overweight": true
          }
        },
        {
          "none": {
            "event": "APP.ITEM.REJECTED",
            "detail.overweight": true,
            "detail.reason": {"ne": "OVERWEIGHT"}
          }
        }
      ]
    },
    {
      "id": "C7",
      "text": "Хрупкий товар тяжелее limit тоже отклоняется, а не получает одиночную коробку.",
      "check": "test",
      "why_check": "Отдельная запись подтверждает отклонение хрупкого сверхтяжёлого товара, а отсутствие его размещения и открытия для него хрупкой коробки исключает обход правила.",
      "expect": [
        {
          "match": {
            "event": "APP.ITEM.REJECTED",
            "detail.fragile": true,
            "detail.overweight": true,
            "detail.reason": "OVERWEIGHT"
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.ITEM.PLACED",
            "detail.fragile": true,
            "detail.overweight": true
          }
        },
        {
          "none": {
            "event": "APP.BOX.OPENED",
            "detail.reason": "FRAGILE",
            "detail.for_overweight_item": true
          }
        }
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C8",
      "text": "Каждый полученный товар имеет ровно одно терминальное назначение: коробка или rejected.",
      "check": "test",
      "why_check": "Каждая запись решения содержит счётчик терминальных назначений 1 и допустимый исход; сводка завершения показывает отсутствие неучтённых, дублированных и некорректных назначений.",
      "expect": [
        {
          "match": {
            "event": "APP.ITEM.DECIDED",
            "detail.terminal_assignment_count": 1,
            "detail.outcome": {"in": ["PLACED", "REJECTED"]},
            "detail.valid_outcome": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.ITEM.DECIDED",
            "detail.terminal_assignment_count": {"ne": 1}
          }
        },
        {
          "none": {
            "event": "APP.ITEM.DECIDED",
            "detail.valid_outcome": false
          }
        }
      ]
    },
    {
      "id": "C9",
      "text": "После завершения прогона не осталось неучтённых или назначенных более одного раза товаров.",
      "check": "test",
      "why_check": "Сводные счётчики вычисляются по всем входным товарам и их терминальным назначениям; нулевые значения доказывают полноту и отсутствие дублирования.",
      "expect": [
        {
          "match": {
            "event": "APP.RUN.COMPLETED",
            "detail.received_count": {"gte": 1},
            "detail.unaccounted_count": 0,
            "detail.duplicate_count": 0,
            "detail.invalid_terminal_count": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.RUN.COMPLETED",
            "detail.unaccounted_count": {"gt": 0}
          }
        },
        {
          "none": {
            "event": "APP.RUN.COMPLETED",
            "detail.duplicate_count": {"gt": 0}
          }
        },
        {
          "none": {
            "event": "APP.RUN.COMPLETED",
            "detail.invalid_terminal_count": {"gt": 0}
          }
        }
      ]
    }
  ]
}
>>>

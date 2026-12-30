<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 916, "completion_tokens": 19331, "total_tokens": 20247, "cached_tokens": 0, "prompt_cache_hit_tokens": 0, "prompt_cache_miss_tokens": 916, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 14771}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.011736, "allowance": 0.0070416, "tokens": {"input": 916, "output": 19331, "reasoning": 14771, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "После каждой укладки вес коробки не больше limit; перевес 0, то есть ровно limit, допустим.",
      "check": "test",
      "why_check": "Каждая укладка пишет box_limit_excess = вес коробки после укладки − limit. Записей с положительным перевесом быть не должно.",
      "expect": [
        {
          "match": {
            "event": "APP.RUN_COMPLETED",
            "detail.completed": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.ITEM_PLACED",
            "detail.box_limit_excess": {
              "gt": 0
            }
          }
        }
      ],
      "counterexample": {
        "text": "Рядом с допустимой укладкой товар положили в коробку с превышением limit.",
        "log": [
          {
            "event": "APP.ITEM_PLACED",
            "detail": {
              "item_id": "a",
              "box_id": "b1",
              "box_limit_excess": 0
            }
          },
          {
            "event": "APP.ITEM_PLACED",
            "detail": {
              "item_id": "b",
              "box_id": "b1",
              "box_limit_excess": 1
            }
          },
          {
            "event": "APP.RUN_COMPLETED",
            "detail": {
              "completed": true
            }
          }
        ]
      }
    },
    {
      "id": "C2",
      "text": "Итоговый вес каждой закрытой коробки не больше limit.",
      "check": "test",
      "why_check": "При закрытии коробки пишется final_limit_excess = итоговый вес − limit. Положительных значений быть не должно.",
      "expect": [
        {
          "match": {
            "event": "APP.RUN_COMPLETED",
            "detail.completed": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.BOX_CLOSED",
            "detail.final_limit_excess": {
              "gt": 0
            }
          }
        }
      ],
      "counterexample": {
        "text": "Одна коробка закрыта в пределах limit, другая — с перевесом.",
        "log": [
          {
            "event": "APP.BOX_CLOSED",
            "detail": {
              "box_id": "b1",
              "final_limit_excess": 0
            }
          },
          {
            "event": "APP.BOX_CLOSED",
            "detail": {
              "box_id": "b2",
              "final_limit_excess": 2
            }
          },
          {
            "event": "APP.RUN_COMPLETED",
            "detail": {
              "completed": true
            }
          }
        ]
      }
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "Обычный товар кладут только в коробку, куда он помещается, и при этом не пропускают более раннюю коробку, куда он помещался.",
      "check": "test",
      "why_check": "Запись укладки содержит selection_limit_excess для выбранной коробки и earlier_fit_count — число более ранних коробок, куда товар помещался. Оба признака нарушения видны в detail.",
      "expect": [
        {
          "none": {
            "event": "APP.ITEM_PLACED",
            "detail.fragile": false,
            "detail.selection_limit_excess": {
              "gt": 0
            }
          }
        },
        {
          "none": {
            "event": "APP.ITEM_PLACED",
            "detail.fragile": false,
            "detail.earlier_fit_count": {
              "gt": 0
            }
          }
        }
      ],
      "counterexample": {
        "text": "Обычный товар сначала уложили по правилу, затем выбрали не помещающуюся коробку и коробку после более ранней подходящей.",
        "log": [
          {
            "event": "APP.ITEM_PLACED",
            "detail": {
              "item_id": "a",
              "fragile": false,
              "selection_limit_excess": 0,
              "earlier_fit_count": 0
            }
          },
          {
            "event": "APP.ITEM_PLACED",
            "detail": {
              "item_id": "b",
              "fragile": false,
              "selection_limit_excess": 1,
              "earlier_fit_count": 0
            }
          },
          {
            "event": "APP.ITEM_PLACED",
            "detail": {
              "item_id": "c",
              "fragile": false,
              "selection_limit_excess": 0,
              "earlier_fit_count": 1
            }
          }
        ]
      }
    },
    {
      "id": "C4",
      "text": "Новую коробку для обычного товара открывают только при отсутствии подходящей существующей; подходящий обычный товар не отклоняют.",
      "check": "test",
      "why_check": "При открытии пишется existing_fit_count — число существовавших коробок, куда товар помещался. При отклонении виден item_limit_excess. Нарушения дают записи BOX_OPENED с existing_fit_count > 0 и ITEM_REJECTED с item_limit_excess <= 0.",
      "expect": [
        {
          "none": {
            "event": "APP.BOX_OPENED",
            "detail.trigger_fragile": false,
            "detail.existing_fit_count": {
              "gt": 0
            }
          }
        },
        {
          "none": {
            "event": "APP.ITEM_REJECTED",
            "detail.fragile": false,
            "detail.item_limit_excess": {
              "lte": 0
            }
          }
        }
      ],
      "counterexample": {
        "text": "Новую коробку открыли при наличии подходящей, а также отклонили обычный товар, который не тяжелее limit.",
        "log": [
          {
            "event": "APP.BOX_OPENED",
            "detail": {
              "box_id": "b1",
              "trigger_item_id": "a",
              "trigger_fragile": false,
              "existing_fit_count": 0
            }
          },
          {
            "event": "APP.BOX_OPENED",
            "detail": {
              "box_id": "b2",
              "trigger_item_id": "b",
              "trigger_fragile": false,
              "existing_fit_count": 1
            }
          },
          {
            "event": "APP.ITEM_REJECTED",
            "detail": {
              "item_id": "c",
              "fragile": false,
              "item_limit_excess": 0
            }
          }
        ]
      }
    }
  ],
  "REQ-0003": [
    {
      "id": "C5",
      "text": "Хрупкий товар, который не тяжелее limit, кладут первым и только в свежеоткрытую одиночную хрупкую коробку.",
      "check": "test",
      "why_check": "Запись укладки хрупкого товара содержит created_new_box, box_kind и item_position_in_box. Нарушение любого условия даёт подходящую запись APP.ITEM_PLACED.",
      "expect": [
        {
          "none": {
            "event": "APP.ITEM_PLACED",
            "detail.fragile": true,
            "detail.created_new_box": false
          }
        },
        {
          "none": {
            "event": "APP.ITEM_PLACED",
            "detail.fragile": true,
            "detail.box_kind": {
              "ne": "FRAGILE_SINGLE"
            }
          }
        },
        {
          "none": {
            "event": "APP.ITEM_PLACED",
            "detail.fragile": true,
            "detail.item_position_in_box": {
              "ne": 1
            }
          }
        }
      ],
      "counterexample": {
        "text": "Один хрупкий товар уложен правильно, другой — в уже существующую коробку.",
        "log": [
          {
            "event": "APP.ITEM_PLACED",
            "detail": {
              "item_id": "a",
              "fragile": true,
              "created_new_box": true,
              "box_kind": "FRAGILE_SINGLE",
              "item_position_in_box": 1
            }
          },
          {
            "event": "APP.ITEM_PLACED",
            "detail": {
              "item_id": "b",
              "fragile": true,
              "created_new_box": false,
              "box_kind": "FRAGILE_SINGLE",
              "item_position_in_box": 1
            }
          }
        ]
      }
    },
    {
      "id": "C6",
      "text": "В коробку хрупкого товара больше ничего не кладут: она остаётся с одним товаром.",
      "check": "test",
      "why_check": "Позиция второго товара в коробке будет больше 1, а при закрытии item_count будет больше 1. Обе записи нарушают отсутствие запрещённых событий.",
      "expect": [
        {
          "none": {
            "event": "APP.ITEM_PLACED",
            "detail.box_kind": "FRAGILE_SINGLE",
            "detail.item_position_in_box": {
              "gt": 1
            }
          }
        },
        {
          "none": {
            "event": "APP.BOX_CLOSED",
            "detail.box_kind": "FRAGILE_SINGLE",
            "detail.item_count": {
              "gt": 1
            }
          }
        }
      ],
      "counterexample": {
        "text": "В хрупкую коробку рядом с правильным единственным товаром положили ещё один товар.",
        "log": [
          {
            "event": "APP.ITEM_PLACED",
            "detail": {
              "item_id": "a",
              "box_id": "b1",
              "box_kind": "FRAGILE_SINGLE",
              "item_position_in_box": 1
            }
          },
          {
            "event": "APP.ITEM_PLACED",
            "detail": {
              "item_id": "b",
              "box_id": "b1",
              "box_kind": "FRAGILE_SINGLE",
              "item_position_in_box": 2
            }
          },
          {
            "event": "APP.BOX_CLOSED",
            "detail": {
              "box_id": "b1",
              "box_kind": "FRAGILE_SINGLE",
              "item_count": 1
            }
          },
          {
            "event": "APP.BOX_CLOSED",
            "detail": {
              "box_id": "b2",
              "box_kind": "FRAGILE_SINGLE",
              "item_count": 2
            }
          }
        ]
      }
    },
    {
      "id": "C7",
      "text": "Хрупкий товар, вес которого не больше limit, не отклоняют.",
      "check": "test",
      "why_check": "Для отклонённого товара пишется item_limit_excess = вес − limit; значение <= 0 означает, что товар не тяжелее limit.",
      "expect": [
        {
          "none": {
            "event": "APP.ITEM_REJECTED",
            "detail.fragile": true,
            "detail.item_limit_excess": {
              "lte": 0
            }
          }
        }
      ],
      "counterexample": {
        "text": "Рядом с правильным отклонением слишком тяжёлого хрупкого товара отклонили хрупкий товар ровно с весом limit.",
        "log": [
          {
            "event": "APP.ITEM_REJECTED",
            "detail": {
              "item_id": "a",
              "fragile": true,
              "item_limit_excess": 2
            }
          },
          {
            "event": "APP.ITEM_REJECTED",
            "detail": {
              "item_id": "b",
              "fragile": true,
              "item_limit_excess": 0
            }
          }
        ]
      }
    }
  ],
  "REQ-0004": [
    {
      "id": "C8",
      "text": "Товар тяжелее limit не кладут в коробку и не открывают для него коробку, включая хрупкий товар.",
      "check": "test",
      "why_check": "При укладке пишется item_limit_excess = вес товара − limit, при открытии под него — trigger_item_limit_excess. Положительные значения означают нарушение.",
      "expect": [
        {
          "none": {
            "event": "APP.ITEM_PLACED",
            "detail.item_limit_excess": {
              "gt": 0
            }
          }
        },
        {
          "none": {
            "event": "APP.BOX_OPENED",
            "detail.trigger_item_limit_excess": {
              "gt": 0
            }
          }
        }
      ],
      "counterexample": {
        "text": "Рядом с допустимыми операциями слишком тяжёлый товар всё же уложили и открыли для него коробку.",
        "log": [
          {
            "event": "APP.ITEM_PLACED",
            "detail": {
              "item_id": "a",
              "item_limit_excess": -1
            }
          },
          {
            "event": "APP.BOX_OPENED",
            "detail": {
              "box_id": "b1",
              "trigger_item_limit_excess": -1
            }
          },
          {
            "event": "APP.ITEM_PLACED",
            "detail": {
              "item_id": "heavy",
              "item_limit_excess": 1
            }
          },
          {
            "event": "APP.BOX_OPENED",
            "detail": {
              "box_id": "b2",
              "trigger_item_limit_excess": 3
            }
          }
        ]
      }
    },
    {
      "id": "C9",
      "text": "Каждый товар тяжелее limit, даже хрупкий, получает отклонение.",
      "check": "test",
      "why_check": "В итоговой записи о товаре видны item_limit_excess и outcome. Для item_limit_excess > 0 outcome обязан быть REJECTED; итоговая сводка также пишет число неотклонённых тяжёлых товаров.",
      "expect": [
        {
          "none": {
            "event": "APP.ITEM_ACCOUNTED",
            "detail.item_limit_excess": {
              "gt": 0
            },
            "detail.outcome": {
              "ne": "REJECTED"
            }
          }
        },
        {
          "none": {
            "event": "APP.RUN_COMPLETED",
            "detail.unrejected_overweight_items": {
              "gt": 0
            }
          }
        }
      ],
      "counterexample": {
        "text": "Один слишком тяжёлый товар отклонён правильно, а хрупкий слишком тяжёлый товар получил другую судьбу.",
        "log": [
          {
            "event": "APP.ITEM_ACCOUNTED",
            "detail": {
              "item_id": "heavy_ok",
              "fragile": false,
              "item_limit_excess": 2,
              "outcome": "REJECTED"
            }
          },
          {
            "event": "APP.ITEM_ACCOUNTED",
            "detail": {
              "item_id": "heavy_fragile",
              "fragile": true,
              "item_limit_excess": 3,
              "outcome": "PLACED"
            }
          },
          {
            "event": "APP.RUN_COMPLETED",
            "detail": {
              "completed": true,
              "unrejected_overweight_items": 1
            }
          }
        ]
      }
    }
  ],
  "REQ-0005": [
    {
      "id": "C10",
      "text": "Каждый принятый товар получает ровно одну итоговую судьбу: одну коробку или отклонение.",
      "check": "test",
      "why_check": "Итог по каждому товару содержит disposition_count и outcome_valid, а RUN_COMPLETED содержит unaccounted_items и multiple_disposition_items. Ноль неучтённых и повторно учтённых товаров вместе с disposition_count = 1 доказывает взаимно однозначное распределение.",
      "expect": [
        {
          "match": {
            "event": "APP.RUN_COMPLETED",
            "detail.completed": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.RUN_COMPLETED",
            "detail.unaccounted_items": {
              "gt": 0
            }
          }
        },
        {
          "none": {
            "event": "APP.RUN_COMPLETED",
            "detail.multiple_disposition_items": {
              "gt": 0
            }
          }
        },
        {
          "none": {
            "event": "APP.ITEM_ACCOUNTED",
            "detail.disposition_count": {
              "ne": 1
            }
          }
        },
        {
          "none": {
            "event": "APP.ITEM_ACCOUNTED",
            "detail.outcome_valid": false
          }
        }
      ],
      "counterexample": {
        "text": "Один товар учтён правильно, другой получил две судьбы, а итог сообщает о неучтённом товаре.",
        "log": [
          {
            "event": "APP.ITEM_ACCOUNTED",
            "detail": {
              "item_id": "a",
              "disposition_count": 1,
              "outcome_valid": true
            }
          },
          {
            "event": "APP.ITEM_ACCOUNTED",
            "detail": {
              "item_id": "b",
              "disposition_count": 2,
              "outcome_valid": false
            }
          },
          {
            "event": "APP.RUN_COMPLETED",
            "detail": {
              "completed": true,
              "unaccounted_items": 1,
              "multiple_disposition_items": 0
            }
          }
        ]
      }
    },
    {
      "id": "C11",
      "text": "Ни один товар не попадает в коробки более одного раза.",
      "check": "test",
      "why_check": "Каждая укладка пишет box_occurrence_index — номер появления этого товара среди укладок в коробки. Вторая укладка даёт индекс больше 1.",
      "expect": [
        {
          "none": {
            "event": "APP.ITEM_PLACED",
            "detail.box_occurrence_index": {
              "gt": 1
            }
          }
        }
      ],
      "counterexample": {
        "text": "Рядом с единственной допустимой укладкой товар уложили в коробки второй раз.",
        "log": [
          {
            "event": "APP.ITEM_PLACED",
            "detail": {
              "item_id": "a",
              "box_id": "b1",
              "box_occurrence_index": 1
            }
          },
          {
            "event": "APP.ITEM_PLACED",
            "detail": {
              "item_id": "a",
              "box_id": "b2",
              "box_occurrence_index": 2
            }
          }
        ]
      }
    }
  ]
}
>>>

<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 916, "completion_tokens": 13860, "total_tokens": 14776, "cached_tokens": 0, "prompt_cache_hit_tokens": 0, "prompt_cache_miss_tokens": 916, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 10781}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0084534, "allowance": 0.00507204, "tokens": {"input": 916, "output": 13860, "reasoning": 10781, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "После каждого помещения товара вес коробки не превышает limit; значение ровно limit допустимо; по всему прогону нет ни одной коробки сверх лимита.",
      "check": "test",
      "why_check": "APP.ITEM.PLACED фиксирует limit_excess как вес коробки после помещения минус limit. Запрет записей с limit_excess > 0 исключает превышение, но не запрещает limit_excess = 0. Итоговая запись APP.RUN.COMPLETE подтверждает, что счётчик нарушений по всему прогону равен нулю.",
      "expect": [
        {
          "match": {
            "event": "APP.RUN.COMPLETE",
            "detail.box_over_limit_count": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.ITEM.PLACED",
            "detail.limit_excess": {
              "gt": 0
            }
          }
        }
      ],
      "counterexample": {
        "text": "В коробку с лимитом 10 кладут ещё 2 кг после корректного заполнения ровно до лимита.",
        "log": [
          {
            "event": "APP.ITEM.PLACED",
            "detail": {
              "item_id": "a",
              "box": "B1",
              "box_weight_after": 10,
              "limit": 10,
              "limit_excess": 0
            }
          },
          {
            "event": "APP.ITEM.PLACED",
            "detail": {
              "item_id": "b",
              "box": "B1",
              "box_weight_after": 12,
              "limit": 10,
              "limit_excess": 2
            }
          },
          {
            "event": "APP.RUN.COMPLETE",
            "detail": {
              "box_over_limit_count": 1
            }
          }
        ]
      }
    }
  ],
  "REQ-0002": [
    {
      "id": "C2",
      "text": "Обычный товар не пропускает подходящую по весу первую коробку и не отклоняется, если он не тяжелее limit; если подходящих коробок нет, факт открытия новой фиксируется без нарушения first-fit.",
      "check": "test",
      "why_check": "APP.BOX.FIT_CHECK для обычного товара фиксирует fits и skipped_before_choice. Запрещена ситуация fits = true при skipped_before_choice = true: значит, подходящая коробка была пропущена до выбора. Отдельное событие APP.ITEM.NON_FIRST_FIT и итоговый счётчик first_fit_violation_count дают независимую фиксацию нарушения. Запрет отклонения обычного товара с overweight = false не позволяет отклонить товар, который должен был открыть новую коробку.",
      "expect": [
        {
          "match": {
            "event": "APP.RUN.COMPLETE",
            "detail.first_fit_violation_count": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.BOX.FIT_CHECK",
            "detail.item_fragile": false,
            "detail.fits": true,
            "detail.skipped_before_choice": true
          }
        },
        {
          "none": {
            "event": "APP.ITEM.NON_FIRST_FIT",
            "detail.item_fragile": false
          }
        },
        {
          "none": {
            "event": "APP.ITEM.REJECTED",
            "detail.item_fragile": false,
            "detail.overweight": false
          }
        }
      ],
      "counterexample": {
        "text": "Обычный товар b помещается в первую по порядку коробку B1, но её пропускают и кладут в более позднюю коробку B2.",
        "log": [
          {
            "event": "APP.BOX.FIT_CHECK",
            "detail": {
              "item_id": "a",
              "item_fragile": false,
              "box": "B1",
              "fits": false,
              "skipped_before_choice": true
            }
          },
          {
            "event": "APP.BOX.FIT_CHECK",
            "detail": {
              "item_id": "b",
              "item_fragile": false,
              "box": "B1",
              "fits": true,
              "skipped_before_choice": true
            }
          },
          {
            "event": "APP.ITEM.NON_FIRST_FIT",
            "detail": {
              "item_id": "b",
              "item_fragile": false
            }
          },
          {
            "event": "APP.RUN.COMPLETE",
            "detail": {
              "first_fit_violation_count": 1
            }
          }
        ]
      }
    }
  ],
  "REQ-0003": [
    {
      "id": "C3",
      "text": "Каждый принятый хрупкий товар помещается в только что открытую для него коробку; в коробке с хрупким товаром никогда не оказывается больше одного товара; подходящий по весу хрупкий товар не отклоняется.",
      "check": "test",
      "why_check": "APP.ITEM.PLACED для хрупкого товара содержит opened_new_box и box_item_count_after. Запрет opened_new_box = false доказывает, что старая коробка не использована. Запрет записей, где box_contains_fragile = true и box_item_count_after > 1, ловит как добавление товара после хрупкого, так и помещение хрупкого в уже занятую коробку. Запрет отклонения хрупкого товара с overweight = false исключает необоснованное отклонение. Итоговые счётчики покрывают отсутствие помещения и совместное хранение.",
      "expect": [
        {
          "match": {
            "event": "APP.RUN.COMPLETE",
            "detail.fragile_not_alone_count": 0,
            "detail.fragile_not_boxed_count": 0,
            "detail.fragile_wrongly_rejected_count": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.ITEM.PLACED",
            "detail.item_fragile": true,
            "detail.opened_new_box": false
          }
        },
        {
          "none": {
            "event": "APP.ITEM.PLACED",
            "detail.box_contains_fragile": true,
            "detail.box_item_count_after": {
              "gt": 1
            }
          }
        },
        {
          "none": {
            "event": "APP.ITEM.REJECTED",
            "detail.item_fragile": true,
            "detail.overweight": false
          }
        }
      ],
      "counterexample": {
        "text": "Хрупкий товар a корректно помещён один в новую коробку B1, но затем в B1 кладут обычный товар b.",
        "log": [
          {
            "event": "APP.BOX.OPENED",
            "detail": {
              "box": "B1",
              "fragile_only": true
            }
          },
          {
            "event": "APP.ITEM.PLACED",
            "detail": {
              "item_id": "a",
              "item_fragile": true,
              "box": "B1",
              "opened_new_box": true,
              "box_contains_fragile": true,
              "box_item_count_after": 1
            }
          },
          {
            "event": "APP.ITEM.PLACED",
            "detail": {
              "item_id": "b",
              "item_fragile": false,
              "box": "B1",
              "opened_new_box": false,
              "box_contains_fragile": true,
              "box_item_count_after": 2
            }
          },
          {
            "event": "APP.RUN.COMPLETE",
            "detail": {
              "fragile_not_alone_count": 1,
              "fragile_not_boxed_count": 0,
              "fragile_wrongly_rejected_count": 0
            }
          }
        ]
      }
    }
  ],
  "REQ-0004": [
    {
      "id": "C4",
      "text": "Товар тяжелее limit не помещается ни в одну коробку, включая хрупкий, и учитывается как отклонённый; для каждого такого товара нет состояния «не помещён и не отклонён».",
      "check": "test",
      "why_check": "APP.ITEM.PLACED содержит overweight = true для товаров тяжелее limit; запрет таких записей доказывает, что тяжёлый товар не попал в коробку. Счётчик overweight_not_rejected_count = 0 и запрет APP.ITEM.OVERWEIGHT_UNHANDLED доказывают, что каждый тяжёлый товар, в том числе хрупкий, получил отклонение.",
      "expect": [
        {
          "match": {
            "event": "APP.RUN.COMPLETE",
            "detail.overweight_not_rejected_count": 0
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
            "event": "APP.ITEM.OVERWEIGHT_UNHANDLED"
          }
        }
      ],
      "counterexample": {
        "text": "Тяжёлый обычный товар корректно отклонён, но тяжёлый хрупкий товар всё равно помещён в новую коробку.",
        "log": [
          {
            "event": "APP.ITEM.REJECTED",
            "detail": {
              "item_id": "a",
              "item_fragile": false,
              "overweight": true,
              "weight": 12,
              "limit": 10,
              "reason": "over_limit"
            }
          },
          {
            "event": "APP.ITEM.PLACED",
            "detail": {
              "item_id": "b",
              "item_fragile": true,
              "overweight": true,
              "weight": 11,
              "limit": 10,
              "box": "B1",
              "opened_new_box": true
            }
          },
          {
            "event": "APP.RUN.COMPLETE",
            "detail": {
              "overweight_not_rejected_count": 1
            }
          }
        ]
      }
    }
  ],
  "REQ-0005": [
    {
      "id": "C5",
      "text": "Каждый исходный товар учтён ровно один раз: либо в помещённых, либо в отклонённых; нет ни пропущенных товаров, ни товаров с несколькими исходами.",
      "check": "test",
      "why_check": "APP.ITEM.OUTCOME_CHECK содержит outcome_count — число исходов товара в PLACED и REJECTED. Запрет outcome_count != 1 ловит как ноль, так и несколько исходов у проверенного товара. События UNACCOUNTED и MULTI_DISPOSITION и итоговые счётчики позволяют обнаружить пропуск или дублирование даже без отдельной проверки товара.",
      "expect": [
        {
          "match": {
            "event": "APP.RUN.COMPLETE",
            "detail.unaccounted_item_count": 0,
            "detail.multiple_outcome_item_count": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.ITEM.OUTCOME_CHECK",
            "detail.outcome_count": {
              "ne": 1
            }
          }
        },
        {
          "none": {
            "event": "APP.ITEM.UNACCOUNTED"
          }
        },
        {
          "none": {
            "event": "APP.ITEM.MULTI_DISPOSITION"
          }
        }
      ],
      "counterexample": {
        "text": "Товар a корректно учтён один раз, а товар b не попал ни в коробку, ни в отклонённые.",
        "log": [
          {
            "event": "APP.ITEM.PLACED",
            "detail": {
              "item_id": "a",
              "box": "B1"
            }
          },
          {
            "event": "APP.ITEM.OUTCOME_CHECK",
            "detail": {
              "item_id": "a",
              "outcome_count": 1
            }
          },
          {
            "event": "APP.ITEM.OUTCOME_CHECK",
            "detail": {
              "item_id": "b",
              "outcome_count": 0
            }
          },
          {
            "event": "APP.ITEM.UNACCOUNTED",
            "detail": {
              "item_id": "b"
            }
          },
          {
            "event": "APP.RUN.COMPLETE",
            "detail": {
              "unaccounted_item_count": 1,
              "multiple_outcome_item_count": 0
            }
          }
        ]
      }
    }
  ]
}
>>>

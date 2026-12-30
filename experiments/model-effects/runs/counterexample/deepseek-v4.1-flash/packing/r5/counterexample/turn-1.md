<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 916, "completion_tokens": 16759, "total_tokens": 17675, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 0, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 11992, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0101928, "allowance": 0.00611568, "tokens": {"input": 916, "output": 16759, "reasoning": 11992, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "После каждого размещения и при закрытии каждой коробки её вес не превышает limit; равенство limit допустимо.",
      "check": "test",
      "why_check": "В ITEM_PLACED фиксируется фактический вес коробки после размещения и флаг capacity_ok, а в BOX_CLOSED — итоговый вес и флаг within_limit. Отсутствие записей с нарушением вместе с итоговым счётчиком нарушений доказывает соблюдение верхней границы для всех коробок.",
      "expect": [
        {
          "match": {
            "event": "APP.RUN_FINISHED",
            "detail.capacity_violations": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.ITEM_PLACED",
            "detail.capacity_ok": false
          }
        },
        {
          "none": {
            "event": "APP.BOX_CLOSED",
            "detail.within_limit": false
          }
        }
      ],
      "counterexample": {
        "text": "Коробку переполнили: после размещения её вес 12 при limit 10.",
        "log": [
          {
            "event": "APP.RUN_FINISHED",
            "detail": {
              "capacity_violations": 0
            }
          },
          {
            "event": "APP.ITEM_PLACED",
            "detail": {
              "item_id": "a",
              "box_index": 0,
              "box_weight_before": 8,
              "weight": 4,
              "box_weight_after": 12,
              "limit": 10,
              "capacity_ok": false
            }
          },
          {
            "event": "APP.BOX_CLOSED",
            "detail": {
              "box_index": 0,
              "total_weight": 12,
              "limit": 10,
              "within_limit": false
            }
          }
        ]
      }
    },
    {
      "id": "C2",
      "text": "Товар весом не больше limit не отклоняется как не поместившийся; в частности, заполнение коробки ровно до limit не является причиной отказа.",
      "check": "test",
      "why_check": "В ITEM_REJECTED отражается, превышал ли товар limit и фактическая причина отказа. Итоговый счётчик ложных отказов по вместимости и отсутствие отказов для не превышающих limit товаров доказывают, что равенство limit не блокирует укладку.",
      "expect": [
        {
          "match": {
            "event": "APP.RUN_FINISHED",
            "detail.false_capacity_rejections": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.ITEM_REJECTED",
            "detail.is_over_limit": false
          }
        }
      ],
      "counterexample": {
        "text": "Товар весом 2 отклонили из-за вместимости, хотя он не тяжелее limit.",
        "log": [
          {
            "event": "APP.RUN_FINISHED",
            "detail": {
              "false_capacity_rejections": 0
            }
          },
          {
            "event": "APP.ITEM_REJECTED",
            "detail": {
              "item_id": "b",
              "weight": 2,
              "limit": 10,
              "is_over_limit": false,
              "reason": "BOX_LIMIT"
            }
          }
        ]
      }
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "Товары обрабатываются в исходном порядке.",
      "check": "test",
      "why_check": "Каждое взятие товара в обработку отмечается в APP.ITEM_SEEN с порядковым индексом и флагом processed_in_order; счётчик нарушений и отсутствие записей с false доказывают соблюдение порядка.",
      "expect": [
        {
          "match": {
            "event": "APP.RUN_FINISHED",
            "detail.order_violations": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.ITEM_SEEN",
            "detail.processed_in_order": false
          }
        }
      ],
      "counterexample": {
        "text": "Товар с индексом 1 начали обрабатывать раньше товара с индексом 0.",
        "log": [
          {
            "event": "APP.RUN_FINISHED",
            "detail": {
              "order_violations": 0
            }
          },
          {
            "event": "APP.ITEM_SEEN",
            "detail": {
              "item_index": 1,
              "item_id": "b",
              "processed_in_order": false
            }
          }
        ]
      }
    },
    {
      "id": "C4",
      "text": "Обычный товар, для которого есть подходящая существующая коробка, помещается в первую по порядку такую коробку.",
      "check": "test",
      "why_check": "В APP.FIRST_FIT_DECISION фиксируются выбранная коробка, факт пропуска более ранней подходящей коробки и итоговый флаг корректности выбора. Отсутствие пропусков и некорректных решений вместе с нулевым счётчиком нарушений доказывает выбор первой подходящей коробки.",
      "expect": [
        {
          "match": {
            "event": "APP.RUN_FINISHED",
            "detail.first_fit_violations": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.FIRST_FIT_DECISION",
            "detail.ordinary": true,
            "detail.skipped_earlier_fitting_box": true
          }
        },
        {
          "none": {
            "event": "APP.FIRST_FIT_DECISION",
            "detail.first_fit_ok": false
          }
        }
      ],
      "counterexample": {
        "text": "Обычный товар положили в коробку 2, пропустив подходящую коробку 0.",
        "log": [
          {
            "event": "APP.RUN_FINISHED",
            "detail": {
              "first_fit_violations": 0
            }
          },
          {
            "event": "APP.FIRST_FIT_DECISION",
            "detail": {
              "item_id": "a",
              "ordinary": true,
              "action": "PLACED_EXISTING",
              "selected_box_index": 2,
              "earlier_fitting_box_index": 0,
              "skipped_earlier_fitting_box": true,
              "first_fit_ok": false
            }
          }
        ]
      }
    },
    {
      "id": "C5",
      "text": "Если ни одна существующая коробка не подходит обычному товару, для него открывают новую коробку, а не отклоняют товар.",
      "check": "test",
      "why_check": "Решение APP.FIRST_FIT_DECISION содержит действие, признак отсутствия подходящих существующих коробок и флаг корректности. Отсутствие открытия новой коробки при наличии места и отсутствие отказа обычному товару, не превышающему limit, доказывают требуемое поведение.",
      "expect": [
        {
          "match": {
            "event": "APP.RUN_FINISHED",
            "detail.first_fit_violations": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.FIRST_FIT_DECISION",
            "detail.ordinary": true,
            "detail.action": "OPENED_NEW",
            "detail.all_existing_boxes_too_full": false
          }
        },
        {
          "none": {
            "event": "APP.FIRST_FIT_DECISION",
            "detail.ordinary": true,
            "detail.action": "REJECTED"
          }
        },
        {
          "none": {
            "event": "APP.ITEM_REJECTED",
            "detail.ordinary": true,
            "detail.is_over_limit": false
          }
        }
      ],
      "counterexample": {
        "text": "Обычный товар отклонили вместо открытия новой коробки, хотя его вес не превышает limit.",
        "log": [
          {
            "event": "APP.RUN_FINISHED",
            "detail": {
              "first_fit_violations": 0
            }
          },
          {
            "event": "APP.FIRST_FIT_DECISION",
            "detail": {
              "item_id": "a",
              "ordinary": true,
              "action": "REJECTED",
              "all_existing_boxes_too_full": true,
              "first_fit_ok": false
            }
          },
          {
            "event": "APP.ITEM_REJECTED",
            "detail": {
              "item_id": "a",
              "ordinary": true,
              "is_over_limit": false,
              "reason": "NO_BOX"
            }
          }
        ]
      }
    }
  ],
  "REQ-0003": [
    {
      "id": "C6",
      "text": "Хрупкий товар, который помещается по весу, помещается только в новую пустую коробку.",
      "check": "test",
      "why_check": "В APP.FRAGILE_PACKED фиксируется, что коробка открыта специально для товара и до него была пуста. Счётчик нарушений и отсутствие записей с признаками повторного использования или непустой коробки доказывают открытие новой коробки для каждого размещённого хрупкого товара.",
      "expect": [
        {
          "match": {
            "event": "APP.RUN_FINISHED",
            "detail.fragile_new_box_violations": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.FRAGILE_PACKED",
            "detail.opened_new_box": false
          }
        },
        {
          "none": {
            "event": "APP.FRAGILE_PACKED",
            "detail.box_was_empty_before": false
          }
        }
      ],
      "counterexample": {
        "text": "Хрупкий товар положили в уже использованную коробку.",
        "log": [
          {
            "event": "APP.RUN_FINISHED",
            "detail": {
              "fragile_new_box_violations": 0
            }
          },
          {
            "event": "APP.FRAGILE_PACKED",
            "detail": {
              "item_id": "f",
              "box_index": 0,
              "opened_new_box": false,
              "box_was_empty_before": false
            }
          }
        ]
      }
    },
    {
      "id": "C7",
      "text": "В коробку с хрупким товаром больше ничего не кладут: она остаётся с одним товаром и блокируется для дальнейшей загрузки.",
      "check": "test",
      "why_check": "В ITEM_PLACED отмечается состояние блокировки коробки до размещения, а в BOX_CLOSED — наличие хрупкого товара и количество товаров. Отсутствие попыток положить что-либо в заблокированную коробку и коробок с хрупким товаром и более чем одним товаром доказывает изоляцию.",
      "expect": [
        {
          "match": {
            "event": "APP.RUN_FINISHED",
            "detail.fragile_isolation_violations": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.ITEM_PLACED",
            "detail.box_locked_before": true
          }
        },
        {
          "none": {
            "event": "APP.BOX_CLOSED",
            "detail.contains_fragile": true,
            "detail.item_count": {
              "gt": 1
            }
          }
        }
      ],
      "counterexample": {
        "text": "После хрупкого товара в его коробку добавили обычный товар.",
        "log": [
          {
            "event": "APP.RUN_FINISHED",
            "detail": {
              "fragile_isolation_violations": 0
            }
          },
          {
            "event": "APP.ITEM_PLACED",
            "detail": {
              "item_id": "b",
              "fragile": false,
              "box_index": 0,
              "box_locked_before": true
            }
          },
          {
            "event": "APP.BOX_CLOSED",
            "detail": {
              "box_index": 0,
              "contains_fragile": true,
              "item_count": 2
            }
          }
        ]
      }
    }
  ],
  "REQ-0004": [
    {
      "id": "C8",
      "text": "Товар тяжелее limit никуда не кладут, в том числе если он хрупкий.",
      "check": "test",
      "why_check": "В каждом размещении фиксируется признак превышения limit, а для хрупких — отдельная запись упаковки. Нулевой счётчик нарушений и отсутствие размещений товаров с is_over_limit=true доказывают, что такие товары не попадают в коробки.",
      "expect": [
        {
          "match": {
            "event": "APP.RUN_FINISHED",
            "detail.overweight_placement_violations": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.ITEM_PLACED",
            "detail.is_over_limit": true
          }
        },
        {
          "none": {
            "event": "APP.FRAGILE_PACKED",
            "detail.is_over_limit": true
          }
        }
      ],
      "counterexample": {
        "text": "Хрупкий товар весом 11 при limit 10 всё равно положили в коробку.",
        "log": [
          {
            "event": "APP.RUN_FINISHED",
            "detail": {
              "overweight_placement_violations": 0
            }
          },
          {
            "event": "APP.ITEM_PLACED",
            "detail": {
              "item_id": "f",
              "weight": 11,
              "limit": 10,
              "fragile": true,
              "is_over_limit": true,
              "box_index": 0
            }
          },
          {
            "event": "APP.FRAGILE_PACKED",
            "detail": {
              "item_id": "f",
              "weight": 11,
              "limit": 10,
              "is_over_limit": true
            }
          }
        ]
      }
    },
    {
      "id": "C9",
      "text": "Каждый товар тяжелее limit попадает в rejected; хрупкость не делает исключения.",
      "check": "test",
      "why_check": "В RUN_FINISHED фиксируются признаки того, что все сверхтяжёлые товары и все сверхтяжёлые хрупкие товары были отклонены. Отсутствие значений false и отсутствие размещений сверхтяжёлых хрупких товаров доказывают обязательность отклонения.",
      "expect": [
        {
          "match": {
            "event": "APP.RUN_FINISHED",
            "detail.all_overweight_rejected": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.RUN_FINISHED",
            "detail.all_overweight_rejected": false
          }
        },
        {
          "none": {
            "event": "APP.RUN_FINISHED",
            "detail.all_fragile_overweight_rejected": false
          }
        },
        {
          "none": {
            "event": "APP.ITEM_PLACED",
            "detail.is_over_limit": true,
            "detail.fragile": true
          }
        }
      ],
      "counterexample": {
        "text": "Сверхтяжёлый хрупкий товар не был отклонён и не попал в rejected.",
        "log": [
          {
            "event": "APP.ITEM_REJECTED",
            "detail": {
              "item_id": "ok",
              "weight": 12,
              "is_over_limit": true,
              "reason": "OVER_LIMIT"
            }
          },
          {
            "event": "APP.RUN_FINISHED",
            "detail": {
              "all_overweight_rejected": false,
              "all_fragile_overweight_rejected": false
            }
          }
        ]
      }
    }
  ],
  "REQ-0005": [
    {
      "id": "C10",
      "text": "Ни один товар не остаётся без результата: каждый имеет запись о размещении либо об отклонении.",
      "check": "test",
      "why_check": "В RUN_FINISHED подсчитывается количество товаров без итогового решения и общий признак полного учёта. Нулевое значение отсутствующих решений и отсутствие счётчика больше нуля доказывают, что ни один входной товар не потерян.",
      "expect": [
        {
          "match": {
            "event": "APP.RUN_FINISHED",
            "detail.missing_outcomes": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.RUN_FINISHED",
            "detail.missing_outcomes": {
              "gt": 0
            }
          }
        },
        {
          "none": {
            "event": "APP.RUN_FINISHED",
            "detail.all_items_accounted": false
          }
        }
      ],
      "counterexample": {
        "text": "Один из увиденных товаров не получил ни размещения, ни отказа.",
        "log": [
          {
            "event": "APP.ITEM_PLACED",
            "detail": {
              "item_id": "b",
              "box_index": 0
            }
          },
          {
            "event": "APP.RUN_FINISHED",
            "detail": {
              "missing_outcomes": 1,
              "all_items_accounted": false
            }
          }
        ]
      }
    },
    {
      "id": "C11",
      "text": "Ни один товар не получает более одного результата: нельзя одновременно оказаться в коробке и в rejected или попасть в две коробки.",
      "check": "test",
      "why_check": "В записях ITEM_PLACED и ITEM_REJECTED фиксируется подсчитанное число итоговых решений для товара, а в RUN_FINISHED — общее число дубликатов. Отсутствие значения больше одного и нулевой счётчик дубликатов доказывают единственность результата.",
      "expect": [
        {
          "match": {
            "event": "APP.RUN_FINISHED",
            "detail.duplicate_outcomes": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.ITEM_PLACED",
            "detail.outcome_count_for_item": {
              "gt": 1
            }
          }
        },
        {
          "none": {
            "event": "APP.ITEM_REJECTED",
            "detail.outcome_count_for_item": {
              "gt": 1
            }
          }
        },
        {
          "none": {
            "event": "APP.RUN_FINISHED",
            "detail.duplicate_outcomes": {
              "gt": 0
            }
          }
        }
      ],
      "counterexample": {
        "text": "Один и тот же товар одновременно оказался в коробке и в rejected.",
        "log": [
          {
            "event": "APP.ITEM_PLACED",
            "detail": {
              "item_id": "a",
              "box_index": 0,
              "outcome_count_for_item": 1
            }
          },
          {
            "event": "APP.ITEM_REJECTED",
            "detail": {
              "item_id": "a",
              "reason": "OVER_LIMIT",
              "outcome_count_for_item": 2
            }
          },
          {
            "event": "APP.RUN_FINISHED",
            "detail": {
              "duplicate_outcomes": 0
            }
          }
        ]
      }
    }
  ]
}
>>>

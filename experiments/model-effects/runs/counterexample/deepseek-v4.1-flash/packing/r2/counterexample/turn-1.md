<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 916, "completion_tokens": 19469, "total_tokens": 20385, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 0, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 15118, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0118188, "allowance": 0.00709128, "tokens": {"input": 916, "output": 19469, "reasoning": 15118, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Итоговый вес каждой коробки не превышает limit; вес, равный limit, допустим.",
      "check": "test",
      "why_check": "Событие APP.BOX.SEALED фиксируется после завершения укладки для каждой открытой коробки и содержит итоговый вес, превышение (final_weight - limit) и признак within_limit. Событие APP.RUN.FINISHED подтверждает, что ни одна открытая коробка не осталась без взвешивания. Поэтому отсутствие within_limit=false и excess>0 у всех запечатанных коробок означает соблюдение ограничения; excess=0 не запрещается.",
      "expect": [
        {
          "match": {
            "event": "APP.RUN.FINISHED",
            "detail.unsealed_boxes": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.BOX.SEALED",
            "detail.within_limit": false
          }
        },
        {
          "none": {
            "event": "APP.BOX.SEALED",
            "detail.excess": {
              "gt": 0
            }
          }
        },
        {
          "none": {
            "event": "APP.RUN.FINISHED",
            "detail.unsealed_boxes": {
              "gt": 0
            }
          }
        },
        {
          "none": {
            "event": "APP.RUN.FINISHED",
            "detail.overweight_boxes": {
              "gt": 0
            }
          }
        }
      ],
      "counterexample": {
        "text": "Одна корректная коробка и одна коробка тяжелее limit; в сводке также учтена превышающая коробка.",
        "log": [
          {
            "event": "APP.BOX.SEALED",
            "detail": {
              "box": 1,
              "final_weight": 9,
              "limit": 10,
              "excess": -1,
              "within_limit": true
            }
          },
          {
            "event": "APP.BOX.SEALED",
            "detail": {
              "box": 2,
              "final_weight": 11,
              "limit": 10,
              "excess": 1,
              "within_limit": false
            }
          },
          {
            "event": "APP.RUN.FINISHED",
            "detail": {
              "unsealed_boxes": 0,
              "overweight_boxes": 1
            }
          }
        ]
      }
    },
    {
      "id": "C2",
      "text": "Коробка с итоговым весом ровно limit не считается превысившей ограничение.",
      "check": "test",
      "why_check": "При excess=0 запись APP.BOX.SEALED обязана иметь within_limit=true. Комбинация excess=0 и within_limit=false прямо показывает ошибочную трактовку равенства как превышения.",
      "expect": [
        {
          "none": {
            "event": "APP.BOX.SEALED",
            "detail.excess": 0,
            "detail.within_limit": false
          }
        }
      ],
      "counterexample": {
        "text": "Рядом с корректной коробкой запечатана коробка ровно на limit, но она помечена как превысившая ограничение.",
        "log": [
          {
            "event": "APP.BOX.SEALED",
            "detail": {
              "box": 1,
              "final_weight": 8,
              "limit": 10,
              "excess": -2,
              "within_limit": true
            }
          },
          {
            "event": "APP.BOX.SEALED",
            "detail": {
              "box": 2,
              "final_weight": 10,
              "limit": 10,
              "excess": 0,
              "within_limit": false
            }
          }
        ]
      }
    }
  ],
  "REQ-0002": [
    {
      "id": "C1",
      "text": "Каждый обычный товар кладётся в первую по порядку подходящую коробку; новая коробка открывается только тогда, когда ни одна существующая не вмещает товар.",
      "check": "test",
      "why_check": "Для каждой записи APP.ITEM.PLACED с fragile=false вычисляются first_fit, skipped_fitting_boxes и opened_new_without_fit_available относительно порядка открытия коробок. first_fit=false означает выбор не первой подходящей коробки; skipped_fitting_boxes>0 — пропуск более ранней подходящей коробки; opened_new_without_fit_available=true — лишнее открытие новой коробки. Отсутствие таких записей означает, что правило первого подходящего места соблюдено для всех обычных размещений. Равенство вместимости входит в проверку как помещающийся товар.",
      "expect": [
        {
          "none": {
            "event": "APP.ITEM.PLACED",
            "detail.fragile": false,
            "detail.first_fit": false
          }
        },
        {
          "none": {
            "event": "APP.ITEM.PLACED",
            "detail.fragile": false,
            "detail.skipped_fitting_boxes": {
              "gt": 0
            }
          }
        },
        {
          "none": {
            "event": "APP.ITEM.PLACED",
            "detail.fragile": false,
            "detail.opened_new_without_fit_available": true
          }
        }
      ],
      "counterexample": {
        "text": "Один обычный товар уложен правильно, а следующий пропустил более раннюю подходящую коробку и был положен в новую.",
        "log": [
          {
            "event": "APP.ITEM.PLACED",
            "detail": {
              "item": "a",
              "box": 1,
              "fragile": false,
              "first_fit": true,
              "skipped_fitting_boxes": 0,
              "opened_new_without_fit_available": false
            }
          },
          {
            "event": "APP.ITEM.PLACED",
            "detail": {
              "item": "b",
              "box": 2,
              "fragile": false,
              "first_fit": false,
              "skipped_fitting_boxes": 1,
              "opened_new_without_fit_available": true
            }
          }
        ]
      }
    }
  ],
  "REQ-0003": [
    {
      "id": "C1",
      "text": "Хрупкий товар кладётся в новую коробку, помеченную как предназначенная только для него, и ни один другой товар в такую коробку не попадает.",
      "check": "test",
      "why_check": "Запись о размещении хрупкого товара содержит box_was_new, box_item_count_before/after и destination_fragile_only. Для корректного хрупкого товара box_was_new=true, count_before=0, count_after=1 и destination_fragile_only=true. Любое последующее размещение в эту коробку видно по destination_fragile_only=true вместе с непустым count_before или fragile=false. Запрет всех таких комбинаций доказывает, что коробка открыта заново и остаётся одиночной.",
      "expect": [
        {
          "none": {
            "event": "APP.ITEM.PLACED",
            "detail.fragile": true,
            "detail.box_was_new": false
          }
        },
        {
          "none": {
            "event": "APP.ITEM.PLACED",
            "detail.fragile": true,
            "detail.box_item_count_before": {
              "gt": 0
            }
          }
        },
        {
          "none": {
            "event": "APP.ITEM.PLACED",
            "detail.fragile": true,
            "detail.box_item_count_after": {
              "gt": 1
            }
          }
        },
        {
          "none": {
            "event": "APP.ITEM.PLACED",
            "detail.fragile": true,
            "detail.destination_fragile_only": false
          }
        },
        {
          "none": {
            "event": "APP.ITEM.PLACED",
            "detail.destination_fragile_only": true,
            "detail.fragile": false
          }
        },
        {
          "none": {
            "event": "APP.ITEM.PLACED",
            "detail.destination_fragile_only": true,
            "detail.box_item_count_before": {
              "gt": 0
            }
          }
        }
      ],
      "counterexample": {
        "text": "Хрупкий товар корректно получил отдельную коробку, но затем в неё положили обычный товар.",
        "log": [
          {
            "event": "APP.ITEM.PLACED",
            "detail": {
              "item": "glass",
              "box": 1,
              "fragile": true,
              "box_was_new": true,
              "box_item_count_before": 0,
              "box_item_count_after": 1,
              "destination_fragile_only": true
            }
          },
          {
            "event": "APP.ITEM.PLACED",
            "detail": {
              "item": "book",
              "box": 1,
              "fragile": false,
              "box_was_new": false,
              "box_item_count_before": 1,
              "box_item_count_after": 2,
              "destination_fragile_only": true
            }
          }
        ]
      }
    }
  ],
  "REQ-0004": [
    {
      "id": "C1",
      "text": "Товар тяжелее limit никогда не размещается в коробке и не остаётся неотклонённым, в том числе если он хрупкий.",
      "check": "test",
      "why_check": "Каждая запись о размещении или отклонении содержит вычисленный признак heavier_than_limit. Запись APP.ITEM.PLACED с heavier_than_limit=true прямо показывает укладку слишком тяжёлого товара. Поле APP.RUN.FINISHED.detail.oversized_unrejected считает товары тяжелее limit, для которых нет отклонения; оно обязано быть нулевым.",
      "expect": [
        {
          "match": {
            "event": "APP.RUN.FINISHED",
            "detail.oversized_unrejected": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.ITEM.PLACED",
            "detail.heavier_than_limit": true
          }
        },
        {
          "none": {
            "event": "APP.RUN.FINISHED",
            "detail.oversized_unrejected": {
              "gt": 0
            }
          }
        }
      ],
      "counterexample": {
        "text": "Один слишком тяжёлый хрупкий товар корректно отклонён, а другой слишком тяжёлый хрупкий товар положен в коробку.",
        "log": [
          {
            "event": "APP.ITEM.REJECTED",
            "detail": {
              "item": "heavy-ok",
              "weight": 11,
              "fragile": true,
              "heavier_than_limit": true,
              "reason": "over_limit",
              "disposition_number_for_item": 1
            }
          },
          {
            "event": "APP.ITEM.PLACED",
            "detail": {
              "item": "heavy-bad",
              "box": 1,
              "weight": 12,
              "fragile": true,
              "heavier_than_limit": true,
              "disposition_number_for_item": 1
            }
          },
          {
            "event": "APP.RUN.FINISHED",
            "detail": {
              "oversized_unrejected": 1
            }
          }
        ]
      }
    },
    {
      "id": "C2",
      "text": "Товар, вес которого не превышает limit (включая равный limit), не отклоняется как слишком тяжёлый.",
      "check": "test",
      "why_check": "В APP.ITEM.REJECTED поле heavier_than_limit=true означает weight>limit, а false — что товар поместился бы по весу. Отсутствие отклонений с heavier_than_limit=false доказывает, что лёгкие, равные limit и хрупкие допустимого веса товары не отклоняются под видом перевеса.",
      "expect": [
        {
          "none": {
            "event": "APP.ITEM.REJECTED",
            "detail.heavier_than_limit": false
          }
        }
      ],
      "counterexample": {
        "text": "Рядом с корректным отклонением действительно тяжёлого товара отклонён хрупкий товар, вес которого не превышает limit.",
        "log": [
          {
            "event": "APP.ITEM.REJECTED",
            "detail": {
              "item": "heavy",
              "weight": 11,
              "fragile": false,
              "heavier_than_limit": true,
              "reason": "over_limit",
              "disposition_number_for_item": 1
            }
          },
          {
            "event": "APP.ITEM.REJECTED",
            "detail": {
              "item": "equal-weight-fragile",
              "weight": 10,
              "fragile": true,
              "heavier_than_limit": false,
              "reason": "over_limit",
              "disposition_number_for_item": 1
            }
          }
        ]
      }
    }
  ],
  "REQ-0005": [
    {
      "id": "C1",
      "text": "Ни один входной товар не потерян: он обязательно имеет размещение в коробке либо попадает в rejected.",
      "check": "test",
      "why_check": "APP.RUN.FINISHED содержит missing_items — число входных id, для которых нет ни APP.ITEM.PLACED, ни APP.ITEM.REJECTED, — и all_accounted. Нулевое missing_items и all_accounted=true при отсутствии ненулевых/ложных сводок означают, что каждый товар получил хотя бы один исход.",
      "expect": [
        {
          "match": {
            "event": "APP.RUN.FINISHED",
            "detail.all_accounted": true,
            "detail.missing_items": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.RUN.FINISHED",
            "detail.all_accounted": false
          }
        },
        {
          "none": {
            "event": "APP.RUN.FINISHED",
            "detail.missing_items": {
              "gt": 0
            }
          }
        }
      ],
      "counterexample": {
        "text": "Один товар корректно оказался в коробке, а второй входной товар не попал ни в коробку, ни в rejected.",
        "log": [
          {
            "event": "APP.ITEM.PLACED",
            "detail": {
              "item": "a",
              "box": 1,
              "fragile": false,
              "disposition_number_for_item": 1
            }
          },
          {
            "event": "APP.RUN.FINISHED",
            "detail": {
              "input_items": 2,
              "accounted_items": 1,
              "missing_items": 1,
              "duplicate_items": 0,
              "invalid_disposition_count": 0,
              "all_accounted": false
            }
          }
        ]
      }
    },
    {
      "id": "C2",
      "text": "Ни один товар не получает более одного исхода: его нельзя одновременно положить в коробки, одновременно отклонить или иначе учесть дважды.",
      "check": "test",
      "why_check": "Каждое терминальное событие содержит disposition_number_for_item: 1 для первого исхода, 2 и больше для повторного. Дополнительно APP.RUN.FINISHED.detail.duplicate_items и invalid_disposition_count считают товары с несколькими исходами. Запрет повторных номеров и положительных счётчиков доказывает ровно одно попадание в коробку или rejected.",
      "expect": [
        {
          "match": {
            "event": "APP.RUN.FINISHED",
            "detail.duplicate_items": 0,
            "detail.invalid_disposition_count": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.RUN.FINISHED",
            "detail.duplicate_items": {
              "gt": 0
            }
          }
        },
        {
          "none": {
            "event": "APP.RUN.FINISHED",
            "detail.invalid_disposition_count": {
              "gt": 0
            }
          }
        },
        {
          "none": {
            "event": "APP.ITEM.PLACED",
            "detail.disposition_number_for_item": {
              "gt": 1
            }
          }
        },
        {
          "none": {
            "event": "APP.ITEM.REJECTED",
            "detail.disposition_number_for_item": {
              "gt": 1
            }
          }
        }
      ],
      "counterexample": {
        "text": "Товар a сначала положен в коробку, а затем ещё и отклонён; товар b при этом учтён корректно.",
        "log": [
          {
            "event": "APP.ITEM.PLACED",
            "detail": {
              "item": "a",
              "box": 1,
              "fragile": false,
              "disposition_number_for_item": 1
            }
          },
          {
            "event": "APP.ITEM.REJECTED",
            "detail": {
              "item": "a",
              "weight": 4,
              "fragile": false,
              "heavier_than_limit": false,
              "disposition_number_for_item": 2
            }
          },
          {
            "event": "APP.ITEM.PLACED",
            "detail": {
              "item": "b",
              "box": 2,
              "fragile": false,
              "disposition_number_for_item": 1
            }
          },
          {
            "event": "APP.RUN.FINISHED",
            "detail": {
              "input_items": 2,
              "accounted_items": 3,
              "missing_items": 0,
              "duplicate_items": 1,
              "invalid_disposition_count": 1,
              "all_accounted": false
            }
          }
        ]
      }
    }
  ]
}
>>>

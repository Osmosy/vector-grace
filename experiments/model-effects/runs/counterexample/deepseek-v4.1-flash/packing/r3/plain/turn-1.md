<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 759, "completion_tokens": 16891, "total_tokens": 17650, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 0, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 13215, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.01024845, "allowance": 0.00614907, "tokens": {"input": 759, "output": 16891, "reasoning": 13215, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C11",
      "text": "Правило вместимости зафиксировано как нестрогое: вес, равный limit, разрешён, а превышение — нет.",
      "check": "test",
      "why_check": "Запись APP.POLICY содержит оператор LTE и признак equal_limit_allowed=true. Одновременно запрещены записи о неверном операторе, об отказе из-за равенства лимиту и о равенстве лимиту при capacity_ok=false, поэтому равенство не должно смешиваться с превышением.",
      "expect": [
        {
          "match": {
            "event": "APP.POLICY",
            "detail.limit_rule": "LTE",
            "detail.equal_limit_allowed": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.POLICY",
            "detail.limit_rule": {
              "ne": "LTE"
            }
          }
        },
        {
          "none": {
            "event": "APP.POLICY",
            "detail.equal_limit_allowed": false
          }
        },
        {
          "none": {
            "event": "APP.PLACED",
            "detail.equal_to_limit": true,
            "detail.capacity_ok": false
          }
        },
        {
          "none": {
            "event": "APP.REJECTED",
            "detail.reason": "EQUAL_LIMIT"
          }
        }
      ]
    },
    {
      "id": "C12",
      "text": "Ни одна коробка не становится тяжелее limit ни при укладке, ни при закрытии.",
      "check": "test",
      "why_check": "После каждой укладки и при закрытии в лог пишутся остаток remaining_after и результат capacity_ok. Запрещены отрицательный остаток и capacity_ok=false, а итоговый счётчик нарушений равен нулю.",
      "expect": [
        {
          "match": {
            "event": "APP.COMPLETE",
            "detail.capacity_violations": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PLACED",
            "detail.capacity_ok": false
          }
        },
        {
          "none": {
            "event": "APP.PLACED",
            "detail.remaining_after": {
              "lt": 0
            }
          }
        },
        {
          "none": {
            "event": "APP.CLOSE",
            "detail.capacity_ok": false
          }
        },
        {
          "none": {
            "event": "APP.CLOSE",
            "detail.remaining_after": {
              "lt": 0
            }
          }
        }
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C21",
      "text": "Обычный товар кладётся в первую по порядку открытую коробку, в которую помещается.",
      "check": "test",
      "why_check": "Каждая укладка обычного товара содержит признаки first_fit_selected, skipped_fitting_box и chosen_is_earliest_fit. Запрещены пропуск подходящей коробки и выбор не самой ранней подходящей; итоговый счётчик нарушений равен нулю.",
      "expect": [
        {
          "match": {
            "event": "APP.POLICY",
            "detail.first_fit_rule": "FIRST_FITTING_BOX"
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PLACED",
            "detail.fragile": false,
            "detail.first_fit_selected": false
          }
        },
        {
          "none": {
            "event": "APP.PLACED",
            "detail.fragile": false,
            "detail.skipped_fitting_box": true
          }
        },
        {
          "none": {
            "event": "APP.PLACED",
            "detail.fragile": false,
            "detail.chosen_is_earliest_fit": false
          }
        },
        {
          "match": {
            "event": "APP.COMPLETE",
            "detail.first_fit_violations": 0
          },
          "min": 1
        }
      ]
    },
    {
      "id": "C22",
      "text": "Новая коробка обычному товару открывается только тогда, когда ни одна открытая коробка не подходит.",
      "check": "test",
      "why_check": "Для обычного товара APP.OPEN обязан иметь reason=NO_FITTING_BOX и no_fitting_box_exists=true. Укладка в новую коробку не может сопровождаться признаком had_fitting_box=true, а укладка в существующую — had_fitting_box=false.",
      "expect": [
        {
          "none": {
            "event": "APP.OPEN",
            "detail.trigger_fragile": false,
            "detail.reason": {
              "ne": "NO_FITTING_BOX"
            }
          }
        },
        {
          "none": {
            "event": "APP.OPEN",
            "detail.trigger_fragile": false,
            "detail.no_fitting_box_exists": false
          }
        },
        {
          "none": {
            "event": "APP.PLACED",
            "detail.fragile": false,
            "detail.chosen_is_new_box": true,
            "detail.had_fitting_box": true
          }
        },
        {
          "none": {
            "event": "APP.PLACED",
            "detail.fragile": false,
            "detail.chosen_is_new_box": false,
            "detail.had_fitting_box": false
          }
        }
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C31",
      "text": "Хрупкий товар в пределах лимита получает новую отдельную коробку и остаётся в ней единственным товаром.",
      "check": "test",
      "why_check": "Каждая укладка хрупкого товара должна иметь chosen_is_new_box=true, box_mode=FRAGILE_SOLO, box_item_count_after=1 и solo_guaranteed=true. Коробка FRAGILE_SOLO не может открываться не хрупким или сверхлимитным товаром; хрупкий товар в пределах лимита не может быть отклонён.",
      "expect": [
        {
          "match": {
            "event": "APP.POLICY",
            "detail.fragile_rule": "NEW_SOLO_BOX"
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PLACED",
            "detail.fragile": true,
            "detail.chosen_is_new_box": false
          }
        },
        {
          "none": {
            "event": "APP.PLACED",
            "detail.fragile": true,
            "detail.box_mode": {
              "ne": "FRAGILE_SOLO"
            }
          }
        },
        {
          "none": {
            "event": "APP.PLACED",
            "detail.fragile": true,
            "detail.box_item_count_after": {
              "ne": 1
            }
          }
        },
        {
          "none": {
            "event": "APP.PLACED",
            "detail.fragile": true,
            "detail.solo_guaranteed": false
          }
        },
        {
          "none": {
            "event": "APP.OPEN",
            "detail.box_mode": "FRAGILE_SOLO",
            "detail.trigger_fragile": false
          }
        },
        {
          "none": {
            "event": "APP.OPEN",
            "detail.box_mode": "FRAGILE_SOLO",
            "detail.trigger_over_limit": true
          }
        },
        {
          "none": {
            "event": "APP.REJECTED",
            "detail.fragile": true,
            "detail.over_limit": false
          }
        },
        {
          "match": {
            "event": "APP.COMPLETE",
            "detail.fragile_solo_violations": 0
          },
          "min": 1
        }
      ]
    },
    {
      "id": "C32",
      "text": "После хрупкого товара в его коробку больше никто не кладётся, и коробка закрывается с одним товаром.",
      "check": "test",
      "why_check": "Запрещены укладки обычных товаров в коробку FRAGILE_SOLO и увеличение числа товаров в ней больше одного. При закрытии такой коробки item_count обязан быть равен единице, а accepts_more не может быть true; дополнительно проверяется, что все коробки закрыты.",
      "expect": [
        {
          "none": {
            "event": "APP.PLACED",
            "detail.box_mode": "FRAGILE_SOLO",
            "detail.fragile": false
          }
        },
        {
          "none": {
            "event": "APP.PLACED",
            "detail.box_mode": "FRAGILE_SOLO",
            "detail.box_item_count_after": {
              "gt": 1
            }
          }
        },
        {
          "none": {
            "event": "APP.CLOSE",
            "detail.box_mode": "FRAGILE_SOLO",
            "detail.item_count": {
              "ne": 1
            }
          }
        },
        {
          "none": {
            "event": "APP.CLOSE",
            "detail.box_mode": "FRAGILE_SOLO",
            "detail.accepts_more": true
          }
        },
        {
          "match": {
            "event": "APP.COMPLETE",
            "detail.all_boxes_closed": true
          },
          "min": 1
        }
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C41",
      "text": "Товар тяжелее limit не кладётся ни в одну коробку и не становится причиной открытия коробки.",
      "check": "test",
      "why_check": "Политика фиксирует REJECT_ALL для сверхлимитных товаров. Запрещены укладки с over_limit=true или within_limit=false, открытия коробок по сверхлимитному товару; итоговый счётчик таких размещений равен нулю.",
      "expect": [
        {
          "match": {
            "event": "APP.POLICY",
            "detail.overweight_rule": "REJECT_ALL"
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PLACED",
            "detail.over_limit": true
          }
        },
        {
          "none": {
            "event": "APP.PLACED",
            "detail.within_limit": false
          }
        },
        {
          "none": {
            "event": "APP.OPEN",
            "detail.trigger_over_limit": true
          }
        },
        {
          "match": {
            "event": "APP.COMPLETE",
            "detail.overweight_placed": 0
          },
          "min": 1
        }
      ]
    },
    {
      "id": "C42",
      "text": "Каждый товар тяжелее limit, включая хрупкий, получает итог REJECTED с причиной OVER_LIMIT.",
      "check": "test",
      "why_check": "Для сверхлимитного товара запрещена любая финальная классификация, кроме REJECTED, включая случай fragile=true. Все записи APP.REJECTED обязаны иметь over_limit=true и reason=OVER_LIMIT; итоговый счётчик неотклонённых сверхлимитных товаров равен нулю.",
      "expect": [
        {
          "match": {
            "event": "APP.COMPLETE",
            "detail.overweight_not_rejected": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.FINAL",
            "detail.over_limit": true,
            "detail.classification": {
              "ne": "REJECTED"
            }
          }
        },
        {
          "none": {
            "event": "APP.FINAL",
            "detail.fragile": true,
            "detail.over_limit": true,
            "detail.classification": "BOX"
          }
        },
        {
          "none": {
            "event": "APP.REJECTED",
            "detail.over_limit": false
          }
        },
        {
          "none": {
            "event": "APP.REJECTED",
            "detail.reason": {
              "ne": "OVER_LIMIT"
            }
          }
        },
        {
          "none": {
            "event": "APP.PLACED",
            "detail.fragile": true,
            "detail.over_limit": true
          }
        }
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C51",
      "text": "Каждый входной товар учтён ровно один раз: без пропусков и повторной классификации.",
      "check": "test",
      "why_check": "Итоговая запись APP.COMPLETE содержит нулевые счётчики неучтённых, повторно классифицированных и недопустимо классифицированных товаров, а также подтверждение совпадения числа полученных и финализированных товаров. У каждой записи APP.FINAL declaration_count равен единице; записи о нарушении REQ-0005 запрещены.",
      "expect": [
        {
          "match": {
            "event": "APP.COMPLETE",
            "detail.all_accounted_once": true,
            "detail.counts_match": true,
            "detail.received_count": {
              "exists": true
            },
            "detail.final_count": {
              "exists": true
            },
            "detail.unclassified_count": 0,
            "detail.multiple_classified_count": 0,
            "detail.invalid_outcome_count": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.FINAL",
            "detail.declaration_count": {
              "ne": 1
            }
          }
        },
        {
          "none": {
            "event": "APP.VIOLATION",
            "detail.requirement": "REQ-0005"
          }
        }
      ]
    },
    {
      "id": "C52",
      "text": "Итог каждого товара — ровно одно размещение в коробке либо ровно одно отклонение.",
      "check": "test",
      "why_check": "Каждая запись APP.FINAL имеет допустимый итог, ровно одно подкрепляющее действие action_count=1 и action_recorded=true. Запрещены недопустимый итог, отсутствие итога или подкрепления и более одного действия; разрешённые итоги — BOX и REJECTED.",
      "expect": [
        {
          "none": {
            "event": "APP.FINAL",
            "detail.outcome_valid": false
          }
        },
        {
          "none": {
            "event": "APP.FINAL",
            "detail.action_recorded": false
          }
        },
        {
          "none": {
            "event": "APP.FINAL",
            "detail.action_count": {
              "ne": 1
            }
          }
        },
        {
          "none": {
            "event": "APP.FINAL",
            "detail.classification": {
              "exists": false
            }
          }
        },
        {
          "none": {
            "event": "APP.COMPLETE",
            "detail.invalid_outcome_count": {
              "gt": 0
            }
          }
        },
        {
          "none": {
            "event": "APP.COMPLETE",
            "detail.unclassified_count": {
              "gt": 0
            }
          }
        }
      ]
    }
  ]
}
>>>

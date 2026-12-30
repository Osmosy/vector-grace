<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 759, "completion_tokens": 13221, "total_tokens": 13980, "cached_tokens": 0, "prompt_cache_hit_tokens": 0, "prompt_cache_miss_tokens": 759, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 9636}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00804645, "allowance": 0.00482787, "tokens": {"input": 759, "output": 13221, "reasoning": 9636, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Ни одна запись об укладке или о завершении коробки не фиксирует превышение limit; при этом в логе есть успешная укладка, для которой превышения нет.",
      "check": "test",
      "why_check": "Для каждой укладки и каждой итоговой коробки пишется булев признак within_limit. Положительная запись показывает, что укладка проверялась, а отсутствие записей со значением false доказывает, что вес ни одной коробки не превысил limit.",
      "expect": [
        {
          "match": {
            "event": "APP.ITEM_PLACED",
            "detail.within_limit": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.ITEM_PLACED",
            "detail.within_limit": false
          }
        },
        {
          "match": {
            "event": "APP.BOX_FINALIZED",
            "detail.within_limit": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.BOX_FINALIZED",
            "detail.within_limit": false
          }
        }
      ]
    },
    {
      "id": "C2",
      "text": "Товар, после укладки которого вес коробки стал ровно равен limit, принят и находится в коробке.",
      "check": "test",
      "why_check": "Запись APP.ITEM_PLACED с at_limit=true создаётся только при успешной укладке, когда итоговый вес коробки равен limit. Её наличие доказывает, что граничное значение разрешено, а не отклоняется.",
      "expect": [
        {
          "match": {
            "event": "APP.ITEM_PLACED",
            "detail.at_limit": true,
            "detail.within_limit": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.ITEM_PLACED",
            "detail.at_limit": true,
            "detail.within_limit": false
          }
        }
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "Если обычный товар помещается в уже открытую коробку, выбирается первая по порядку подходящая коробка.",
      "check": "test",
      "why_check": "Для каждого обычного товара пишется решение APP.NORMAL_BOX_SELECTED. Режим EXISTING_FIRST_FIT с chosen_is_lowest_order_fit=true означает выбор минимальной по порядку подходящей коробки. Записи с false или skipped_fitting_box=true запрещены, то есть пропуск подходящей коробки проявился бы в логе.",
      "expect": [
        {
          "match": {
            "event": "APP.NORMAL_BOX_SELECTED",
            "detail.mode": "EXISTING_FIRST_FIT",
            "detail.chosen_is_lowest_order_fit": true,
            "detail.rule_ok": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.NORMAL_BOX_SELECTED",
            "detail.mode": "EXISTING_FIRST_FIT",
            "detail.chosen_is_lowest_order_fit": false
          }
        },
        {
          "none": {
            "event": "APP.NORMAL_BOX_SELECTED",
            "detail.mode": "EXISTING_FIRST_FIT",
            "detail.skipped_fitting_box": true
          }
        }
      ]
    },
    {
      "id": "C4",
      "text": "Если обычному товару ни одна открытая коробка не подходит, для него открывается новая коробка.",
      "check": "test",
      "why_check": "Решение NEW_NO_FIT с existing_fit_found=false показывает, что подходящей коробки не было, а парная запись APP.BOX_OPENED с reason=NORMAL_NO_FIT и opened_for_item=true показывает фактическое открытие новой коробки. Запись NEW_NO_FIT при existing_fit_found=true запрещена.",
      "expect": [
        {
          "match": {
            "event": "APP.NORMAL_BOX_SELECTED",
            "detail.mode": "NEW_NO_FIT",
            "detail.existing_fit_found": false,
            "detail.rule_ok": true
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.BOX_OPENED",
            "detail.reason": "NORMAL_NO_FIT",
            "detail.existing_fit_found": false,
            "detail.opened_for_item": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.NORMAL_BOX_SELECTED",
            "detail.mode": "NEW_NO_FIT",
            "detail.existing_fit_found": true
          }
        },
        {
          "none": {
            "event": "APP.BOX_OPENED",
            "detail.reason": "NORMAL_NO_FIT",
            "detail.existing_fit_found": true
          }
        }
      ]
    },
    {
      "id": "C5",
      "text": "Ни одно решение по обычному товару не помечено как нарушающее правило выбора коробки.",
      "check": "test",
      "why_check": "Поле rule_ok вычисляется при каждом выборе коробки для обычного товара. Наличие хотя бы одного решения с rule_ok=false или skipped_fitting_box=true означало бы нарушение порядка выбора; таких записей нет.",
      "expect": [
        {
          "none": {
            "event": "APP.NORMAL_BOX_SELECTED",
            "detail.rule_ok": false
          }
        },
        {
          "none": {
            "event": "APP.NORMAL_BOX_SELECTED",
            "detail.skipped_fitting_box": true
          }
        }
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C6",
      "text": "Каждый принятый хрупкий товар уложен в новую коробку, зарезервированную за ним; эта коробка открыта с причиной FRAGILE.",
      "check": "test",
      "why_check": "Укладка хрупкого товара сопровождается new_box=true и fragile_owner=true, а открытие его коробки — reason=FRAGILE и fragile_reserved=true. Запрещённые записи ловят укладку принятого хрупкого товара не в новую коробку.",
      "expect": [
        {
          "match": {
            "event": "APP.ITEM_PLACED",
            "detail.fragile": true,
            "detail.new_box": true,
            "detail.fragile_owner": true,
            "detail.into_fragile_reserved_box": true
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.BOX_OPENED",
            "detail.reason": "FRAGILE",
            "detail.fragile_reserved": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.ITEM_PLACED",
            "detail.fragile": true,
            "detail.new_box": false
          }
        },
        {
          "none": {
            "event": "APP.BOX_OPENED",
            "detail.reason": "FRAGILE",
            "detail.fragile_reserved": false
          }
        }
      ]
    },
    {
      "id": "C7",
      "text": "В коробку, зарезервированную для хрупкого товара, не уложен никакой другой товар.",
      "check": "test",
      "why_check": "При каждой укладке в зарезервированную коробку пишется is_fragile_owner. Запись into_fragile_reserved_box=true с is_fragile_owner=false означала бы добавление второго товара в хрупкую коробку; таких записей нет.",
      "expect": [
        {
          "none": {
            "event": "APP.ITEM_PLACED",
            "detail.into_fragile_reserved_box": true,
            "detail.is_fragile_owner": false
          }
        }
      ]
    },
    {
      "id": "C8",
      "text": "Каждая завершённая коробка, зарезервированная для хрупкого товара, содержит ровно один товар.",
      "check": "test",
      "why_check": "При закрытии коробки логируется итоговое item_count. Наличие коробки с fragile_reserved=true и item_count=1 вместе с запретом item_count меньше или больше 1 доказывает, что хрупкий товар действительно ехал один.",
      "expect": [
        {
          "match": {
            "event": "APP.BOX_FINALIZED",
            "detail.fragile_reserved": true,
            "detail.item_count": 1
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.BOX_FINALIZED",
            "detail.fragile_reserved": true,
            "detail.item_count": {
              "gt": 1
            }
          }
        },
        {
          "none": {
            "event": "APP.BOX_FINALIZED",
            "detail.fragile_reserved": true,
            "detail.item_count": {
              "lt": 1
            }
          }
        }
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C9",
      "text": "Товар тяжелее limit попадает в rejected как OVERWEIGHT; это происходит также для хрупкого товара.",
      "check": "test",
      "why_check": "Для каждого отклонения пишется heavier_than_limit и reason. Наличие записи с heavier_than_limit=true и reason=OVERWEIGHT доказывает отклонение тяжеловеса, а отдельная запись с fragile=true доказывает, что хрупкость не отменяет отклонение. Запрет heavier_than_limit=false у отклонённых не даёт маскировать это другой причиной.",
      "expect": [
        {
          "match": {
            "event": "APP.ITEM_REJECTED",
            "detail.heavier_than_limit": true,
            "detail.reason": "OVERWEIGHT"
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.ITEM_REJECTED",
            "detail.heavier_than_limit": true,
            "detail.fragile": true,
            "detail.reason": "OVERWEIGHT"
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.ITEM_REJECTED",
            "detail.heavier_than_limit": false
          }
        }
      ]
    },
    {
      "id": "C10",
      "text": "Ни один товар тяжелее limit не был уложен в коробку.",
      "check": "test",
      "why_check": "Каждая запись об укладке содержит вычисленный признак heavier_than_limit. Запись APP.ITEM_PLACED с heavier_than_limit=true означала бы нарушение; таких записей нет.",
      "expect": [
        {
          "none": {
            "event": "APP.ITEM_PLACED",
            "detail.heavier_than_limit": true
          }
        }
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C11",
      "text": "Для каждого обработанного товара зафиксирован ровно один допустимый результат: BOXED или REJECTED.",
      "check": "test",
      "why_check": "Событие APP.ITEM_FINALIZED содержит outcome, disposition_count, равный числу зарегистрированных способов размещения товара, и признак exactly_one. Положительная запись подтверждает наличие проверки, а запрет disposition_count меньше или больше 1 и exactly_one=false исключает отсутствие результата или двойное размещение.",
      "expect": [
        {
          "match": {
            "event": "APP.ITEM_FINALIZED",
            "detail.outcome": {
              "in": [
                "BOXED",
                "REJECTED"
              ]
            },
            "detail.disposition_count": 1,
            "detail.exactly_one": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.ITEM_FINALIZED",
            "detail.exactly_one": false
          }
        },
        {
          "none": {
            "event": "APP.ITEM_FINALIZED",
            "detail.disposition_count": {
              "gt": 1
            }
          }
        },
        {
          "none": {
            "event": "APP.ITEM_FINALIZED",
            "detail.disposition_count": {
              "lt": 1
            }
          }
        }
      ]
    },
    {
      "id": "C12",
      "text": "Ни один товар не имеет одновременно результата в коробке и в rejected.",
      "check": "test",
      "why_check": "В итоговой записи о товаре раздельно логируются placed_count и rejected_count. Запрет любого из счётчиков больше 1, а также записей с disposition_count не равным 1 исключает двойное назначение товара.",
      "expect": [
        {
          "none": {
            "event": "APP.ITEM_FINALIZED",
            "detail.placed_count": {
              "gt": 1
            }
          }
        },
        {
          "none": {
            "event": "APP.ITEM_FINALIZED",
            "detail.rejected_count": {
              "gt": 1
            }
          }
        },
        {
          "none": {
            "event": "APP.ITEM_FINALIZED",
            "detail.disposition_count": {
              "gt": 1
            }
          }
        }
      ]
    },
    {
      "id": "C13",
      "text": "Итоговая сводка прогона подтверждает, что все входные товары учтены ровно по одному разу.",
      "check": "test",
      "why_check": "Событие APP.RUN_COMPLETED содержит независимый итог all_items_exactly_once и счётчики неучтённых и многократно учтённых товаров. Значение all_items_exactly_once=true и нулевые счётчики доказывают выполнение REQ-0005 для всего прогона, а не только для отдельных записей.",
      "expect": [
        {
          "match": {
            "event": "APP.RUN_COMPLETED",
            "detail.all_items_exactly_once": true,
            "detail.unaccounted_items": 0,
            "detail.multi_accounted_items": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.RUN_COMPLETED",
            "detail.all_items_exactly_once": false
          }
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
            "detail.multi_accounted_items": {
              "gt": 0
            }
          }
        }
      ]
    }
  ]
}
>>>

<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 759, "completion_tokens": 18000, "total_tokens": 18759, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 14231}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.01091385, "allowance": 0.00654831, "tokens": {"input": 759, "output": 18000, "reasoning": 14231, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Вес каждой коробки после любого размещения и после закрытия не превышает limit.",
      "check": "test",
      "why_check": "В APP.ITEM_PLACED и APP.BOX_CLOSED записывается remainingCapacity = limit - вес коробки. Запрещённые записи с отрицательным остатком доказывают отсутствие переполнения, а итоговый флаг подтверждает проверку всех коробок.",
      "expect": [
        {
          "none": {
            "event": "APP.ITEM_PLACED",
            "detail.remainingCapacity": {"lt": 0}
          }
        },
        {
          "none": {
            "event": "APP.BOX_CLOSED",
            "detail.remainingCapacity": {"lt": 0}
          }
        },
        {
          "match": {
            "event": "APP.RUN_COMPLETED",
            "detail.allBoxesWithinLimit": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.RUN_COMPLETED",
            "detail.allBoxesWithinLimit": false
          }
        }
      ]
    },
    {
      "id": "C2",
      "text": "Вес коробки, ровно равный limit, считается допустимым: такая коробка или размещение не отклоняются как не помещающиеся.",
      "check": "test",
      "why_check": "APP.FIT_CHECK с remainingAfter = 0 обязан иметь fits = true; отклонение с excessOverLimit = 0 запрещено; итоговый флаг отдельно фиксирует, что граница равенства обработана как помещающаяся.",
      "expect": [
        {
          "none": {
            "event": "APP.FIT_CHECK",
            "detail.remainingAfter": 0,
            "detail.fits": false
          }
        },
        {
          "none": {
            "event": "APP.ITEM_REJECTED",
            "detail.excessOverLimit": 0
          }
        },
        {
          "none": {
            "event": "APP.WEIGHT_CHECK",
            "detail.overLimit": false,
            "detail.action": "REJECT"
          }
        },
        {
          "match": {
            "event": "APP.RUN_COMPLETED",
            "detail.equalityNeverRejected": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.RUN_COMPLETED",
            "detail.equalityNeverRejected": false
          }
        }
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "Обычный товар при наличии подходящей обычной коробки выбирает первую подходящую коробку в порядке открытия.",
      "check": "test",
      "why_check": "APP.FIRST_FIT_DECISION фиксирует firstFitSatisfied, а APP.FIT_CHECK — проверку кандидатов в порядке открытия. Запрещены пропуск порядка, проверка эксклюзивной коробки и выбор не по правилу first-fit; итоговый флаг обобщает результат для всех обычных товаров.",
      "expect": [
        {
          "none": {
            "event": "APP.FIRST_FIT_DECISION",
            "detail.firstFitSatisfied": false
          }
        },
        {
          "none": {
            "event": "APP.FIT_CHECK",
            "detail.checkedInOpenOrder": false
          }
        },
        {
          "none": {
            "event": "APP.FIT_CHECK",
            "detail.boxExclusive": true
          }
        },
        {
          "none": {
            "event": "APP.ITEM_PLACED",
            "detail.fragile": false,
            "detail.placementRule": {"ne": "FIRST_FIT_OR_NEW"}
          }
        },
        {
          "match": {
            "event": "APP.RUN_COMPLETED",
            "detail.ordinaryFirstFitAll": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.RUN_COMPLETED",
            "detail.ordinaryFirstFitAll": false
          }
        }
      ]
    },
    {
      "id": "C4",
      "text": "Обычный товар открывает новую коробку только тогда, когда ни одна существующая доступная коробка не подходит; при отсутствии подходящей коробки новая коробка действительно открывается.",
      "check": "test",
      "why_check": "APP.FIRST_FIT_DECISION содержит hadFittingBox и openedNewBox. Запрещены обе противоречащие комбинации: открытие новой при наличии подходящей и отказ от открытия новой при отсутствии подходящей. Итоговый флаг подтверждает правило для всех обычных товаров.",
      "expect": [
        {
          "none": {
            "event": "APP.FIRST_FIT_DECISION",
            "detail.hadFittingBox": true,
            "detail.openedNewBox": true
          }
        },
        {
          "none": {
            "event": "APP.FIRST_FIT_DECISION",
            "detail.hadFittingBox": false,
            "detail.openedNewBox": false
          }
        },
        {
          "match": {
            "event": "APP.RUN_COMPLETED",
            "detail.ordinaryNewBoxOnlyWhenNoFit": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.RUN_COMPLETED",
            "detail.ordinaryNewBoxOnlyWhenNoFit": false
          }
        }
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C5",
      "text": "Хрупкий товар весом не более limit всегда открывает новую эксклюзивную коробку и размещается в ней первым.",
      "check": "test",
      "why_check": "Для каждого размещения хрупкого товара APP.ITEM_PLACED обязан иметь openedNewBox = true, exclusiveBox = true и boxItemCountBefore = 0. Итоговый флаг дополнительно подтверждает выполнение правила для всех хрупких товаров.",
      "expect": [
        {
          "none": {
            "event": "APP.ITEM_PLACED",
            "detail.fragile": true,
            "detail.openedNewBox": false
          }
        },
        {
          "none": {
            "event": "APP.ITEM_PLACED",
            "detail.fragile": true,
            "detail.exclusiveBox": false
          }
        },
        {
          "none": {
            "event": "APP.ITEM_PLACED",
            "detail.fragile": true,
            "detail.boxItemCountBefore": {"gt": 0}
          }
        },
        {
          "match": {
            "event": "APP.RUN_COMPLETED",
            "detail.fragileExclusiveAll": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.RUN_COMPLETED",
            "detail.fragileExclusiveAll": false
          }
        }
      ]
    },
    {
      "id": "C6",
      "text": "В коробку, открытую для хрупкого товара, после него не помещается ни один другой товар; в ней остаётся ровно один товар.",
      "check": "test",
      "why_check": "Любое повторное размещение в эксклюзивной коробке дало бы boxItemCountBefore > 0 или boxItemCountAfter > 1. Закрытие такой коробки с количеством товаров, отличным от 1, запрещено; итоговый флаг подтверждает изоляцию.",
      "expect": [
        {
          "none": {
            "event": "APP.ITEM_PLACED",
            "detail.exclusiveBox": true,
            "detail.boxItemCountBefore": {"gt": 0}
          }
        },
        {
          "none": {
            "event": "APP.ITEM_PLACED",
            "detail.exclusiveBox": true,
            "detail.boxItemCountAfter": {"gt": 1}
          }
        },
        {
          "none": {
            "event": "APP.BOX_CLOSED",
            "detail.exclusiveBox": true,
            "detail.itemCount": {"ne": 1}
          }
        },
        {
          "match": {
            "event": "APP.RUN_COMPLETED",
            "detail.fragileBoxesStayAlone": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.RUN_COMPLETED",
            "detail.fragileBoxesStayAlone": false
          }
        }
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C7",
      "text": "Товар тяжелее limit никогда не размещается в коробке, в том числе если он хрупкий.",
      "check": "test",
      "why_check": "excessOverLimit > 0 означает вес товара больше limit. Запрещены записи о размещении такого товара, а проверка веса обязана для него выбрать действие REJECT. Итоговый флаг подтверждает отсутствие переполненных размещений.",
      "expect": [
        {
          "none": {
            "event": "APP.ITEM_PLACED",
            "detail.excessOverLimit": {"gt": 0}
          }
        },
        {
          "none": {
            "event": "APP.WEIGHT_CHECK",
            "detail.overLimit": true,
            "detail.action": {"ne": "REJECT"}
          }
        },
        {
          "match": {
            "event": "APP.RUN_COMPLETED",
            "detail.overweightNeverPacked": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.RUN_COMPLETED",
            "detail.overweightNeverPacked": false
          }
        }
      ]
    },
    {
      "id": "C8",
      "text": "Каждый товар тяжелее limit попадает в rejected независимо от хрупкости, а товары весом не более limit не отклоняются.",
      "check": "test",
      "why_check": "APP.WEIGHT_CHECK для overLimit = true обязан иметь action = REJECT, а для overLimit = false — не REJECT. Любой APP.ITEM_REJECTED обязан иметь excessOverLimit > 0 и причину OVER_LIMIT. Итоговый флаг связывает вес и отклонение.",
      "expect": [
        {
          "none": {
            "event": "APP.WEIGHT_CHECK",
            "detail.overLimit": true,
            "detail.action": {"ne": "REJECT"}
          }
        },
        {
          "none": {
            "event": "APP.WEIGHT_CHECK",
            "detail.overLimit": false,
            "detail.action": "REJECT"
          }
        },
        {
          "none": {
            "event": "APP.ITEM_REJECTED",
            "detail.excessOverLimit": {"lte": 0}
          }
        },
        {
          "none": {
            "event": "APP.ITEM_REJECTED",
            "detail.reason": {"ne": "OVER_LIMIT"}
          }
        },
        {
          "match": {
            "event": "APP.RUN_COMPLETED",
            "detail.overweightAllRejected": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.RUN_COMPLETED",
            "detail.overweightAllRejected": false
          }
        }
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C9",
      "text": "Каждый исходный товар получает ровно один итог — размещение в одной коробке либо отклонение; пропусков, повторных размещений и двойных исходов нет.",
      "check": "test",
      "why_check": "APP.ITEM_FINALIZED фиксирует счётчики учёта и число исходов для товара; APP.ITEM_PLACED и APP.ITEM_REJECTED фиксируют накопленные счётчики размещений и отклонений. Запрещены любые значения, отличные от одного исхода, и ненулевые расхождения учёта в итоговой записи.",
      "expect": [
        {
          "none": {
            "event": "APP.ITEM_FINALIZED",
            "detail.accountingCountForItem": {"ne": 1}
          }
        },
        {
          "none": {
            "event": "APP.ITEM_FINALIZED",
            "detail.outcomeCount": {"ne": 1}
          }
        },
        {
          "none": {
            "event": "APP.ITEM_FINALIZED",
            "detail.dispositionValid": false
          }
        },
        {
          "none": {
            "event": "APP.ITEM_PLACED",
            "detail.placementCountForItemAfter": {"gt": 1}
          }
        },
        {
          "none": {
            "event": "APP.ITEM_REJECTED",
            "detail.rejectionCountForItemAfter": {"gt": 1}
          }
        },
        {
          "none": {
            "event": "APP.RUN_COMPLETED",
            "detail.unaccountedCount": {"ne": 0}
          }
        },
        {
          "none": {
            "event": "APP.RUN_COMPLETED",
            "detail.duplicateCount": {"ne": 0}
          }
        },
        {
          "none": {
            "event": "APP.RUN_COMPLETED",
            "detail.multiOutcomeCount": {"ne": 0}
          }
        },
        {
          "none": {
            "event": "APP.RUN_COMPLETED",
            "detail.accountingDelta": {"ne": 0}
          }
        },
        {
          "none": {
            "event": "APP.RUN_COMPLETED",
            "detail.outcomeDelta": {"ne": 0}
          }
        },
        {
          "match": {
            "event": "APP.RUN_COMPLETED",
            "detail.everyItemExactlyOnce": true,
            "detail.accountingBalanced": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.RUN_COMPLETED",
            "detail.everyItemExactlyOnce": false
          }
        },
        {
          "none": {
            "event": "APP.RUN_COMPLETED",
            "detail.accountingBalanced": false
          }
        }
      ]
    },
    {
      "id": "C10",
      "text": "Коробки идут в порядке открытия, товары внутри каждой коробки — в порядке укладки, а rejected — в порядке исходных товаров.",
      "check": "test",
      "why_check": "События открытия, размещения и отклонения содержат признаки проверки требуемого порядка, а APP.RUN_COMPLETED агрегирует проверки порядка коробок, порядка товаров внутри коробок и порядка rejected. Запрещены любые отрицательные признаки и итоговые флаги.",
      "expect": [
        {
          "none": {
            "event": "APP.BOX_OPENED",
            "detail.inOpenOrder": false
          }
        },
        {
          "none": {
            "event": "APP.ITEM_PLACED",
            "detail.inRequiredOrder": false
          }
        },
        {
          "none": {
            "event": "APP.ITEM_REJECTED",
            "detail.inRequiredOrder": false
          }
        },
        {
          "none": {
            "event": "APP.RUN_COMPLETED",
            "detail.boxOrderMatchesOpenOrder": false
          }
        },
        {
          "none": {
            "event": "APP.RUN_COMPLETED",
            "detail.boxItemOrderMatchesPlacement": false
          }
        },
        {
          "none": {
            "event": "APP.RUN_COMPLETED",
            "detail.rejectedOrderMatchesInput": false
          }
        },
        {
          "match": {
            "event": "APP.RUN_COMPLETED",
            "detail.outputOrderPreserved": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.RUN_COMPLETED",
            "detail.outputOrderPreserved": false
          }
        }
      ]
    }
  ]
}
>>>

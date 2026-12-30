<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 759, "completion_tokens": 9536, "total_tokens": 10295, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 7008}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00583545, "allowance": 0.00350127, "tokens": {"input": 759, "output": 9536, "reasoning": 7008, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "После каждого размещения вес коробки не превышает limit; равенство limit считается допустимым.",
      "check": "test",
      "why_check": "Для каждого размещения APP.ITEM_PLACED пишется вычисленный признак withinLimit = (вес коробки после размещения <= limit). Флаг сводки boxWeightLimitOk обновляется по тем же проверкам и всегда присутствует в APP.RUN_FINALIZED.",
      "expect": [
        {
          "match": {
            "event": "APP.RUN_FINALIZED",
            "detail.boxWeightLimitOk": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.ITEM_PLACED",
            "detail.withinLimit": false
          }
        },
        {
          "none": {
            "event": "APP.ITEM_PLACED",
            "detail.withinLimit": {
              "exists": false
            }
          }
        }
      ]
    },
    {
      "id": "C2",
      "text": "Итоговый вес каждой открытой коробки не превышает limit.",
      "check": "test",
      "why_check": "При завершении работы для каждой открытой коробки пишется APP.BOX_FINALIZED с вычисленным признаком withinLimit по её итоговому весу. Ни одна финальная коробка не может иметь withinLimit=false или не содержать этот признак.",
      "expect": [
        {
          "none": {
            "event": "APP.BOX_FINALIZED",
            "detail.withinLimit": false
          }
        },
        {
          "none": {
            "event": "APP.BOX_FINALIZED",
            "detail.withinLimit": {
              "exists": false
            }
          }
        }
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "Обычный товар выбирает первую по порядку коробку, в которую помещается; более ранняя подходящая коробка не пропускается.",
      "check": "test",
      "why_check": "Для каждого размещения обычного товара пишется firstFitRuleSatisfied и earlierFitSkipped. Первый равен true только тогда, когда выбранная коробка является первой подходящей при последовательном просмотре; второй равен true только при пропуске более ранней подходящей коробки. Сводный флаг firstFitOk проверяет то же условие по всем решениям.",
      "expect": [
        {
          "match": {
            "event": "APP.RUN_FINALIZED",
            "detail.firstFitOk": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.ITEM_PLACED",
            "detail.fragile": false,
            "detail.firstFitRuleSatisfied": false
          }
        },
        {
          "none": {
            "event": "APP.ITEM_PLACED",
            "detail.fragile": false,
            "detail.earlierFitSkipped": true
          }
        },
        {
          "none": {
            "event": "APP.ITEM_PLACED",
            "detail.fragile": false,
            "detail.firstFitRuleSatisfied": {
              "exists": false
            }
          }
        }
      ]
    },
    {
      "id": "C4",
      "text": "Если ни одна существующая коробка не подходит обычному товару, открывается новая коробка.",
      "check": "test",
      "why_check": "APP.ITEM_PLACED содержит openedNewBox и noFittingExistingBox. Запись с openedNewBox=true для обычного товара обязана иметь noFittingExistingBox=true; обратный случай означал бы открытие коробки при наличии подходящей.",
      "expect": [
        {
          "none": {
            "event": "APP.ITEM_PLACED",
            "detail.fragile": false,
            "detail.openedNewBox": true,
            "detail.noFittingExistingBox": false
          }
        },
        {
          "none": {
            "event": "APP.ITEM_PLACED",
            "detail.fragile": false,
            "detail.openedNewBox": true,
            "detail.noFittingExistingBox": {
              "exists": false
            }
          }
        }
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C5",
      "text": "Принятый хрупкий товар открывает новую коробку и остаётся в ней единственным товаром.",
      "check": "test",
      "why_check": "Для каждого размещённого хрупкого товара пишутся openedNewBox=true, boxItemCountAfter=1 и fragileIsolated=true. Сводный флаг fragileIsolatedOk проверяет изоляцию всех размещённых хрупких товаров.",
      "expect": [
        {
          "match": {
            "event": "APP.RUN_FINALIZED",
            "detail.fragileIsolatedOk": true
          },
          "min": 1
        },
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
            "detail.boxItemCountAfter": {
              "ne": 1
            }
          }
        },
        {
          "none": {
            "event": "APP.ITEM_PLACED",
            "detail.fragile": true,
            "detail.fragileIsolated": false
          }
        }
      ]
    },
    {
      "id": "C6",
      "text": "После укладки хрупкого товара в его коробку не добавляется ни один другой товар.",
      "check": "test",
      "why_check": "Коробка, открытая для хрупкого товара, имеет boxMode=FRAGILE_SINGLE. Любое последующее размещение в такую коробку записывается как APP.ITEM_PLACED с boxMode=FRAGILE_SINGLE и fragile=false, что запрещено проверкой.",
      "expect": [
        {
          "none": {
            "event": "APP.ITEM_PLACED",
            "detail.boxMode": "FRAGILE_SINGLE",
            "detail.fragile": false
          }
        },
        {
          "none": {
            "event": "APP.ITEM_PLACED",
            "detail.fragile": false,
            "detail.packedIntoFragileBox": true
          }
        }
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C7",
      "text": "Товар тяжелее limit отклоняется независимо от признака fragile и никогда не размещается в коробке.",
      "check": "test",
      "why_check": "Каждый обработанный товар получает APP.ITEM_HANDLED с признаком overweight и итогом disposition. Для overweight=true разрешён только disposition=REJECTED; размещение такого товара фиксируется в APP.ITEM_PLACED только с overweight=false. Сводный флаг overweightRejectedOk проверяет правило по всем товарам.",
      "expect": [
        {
          "match": {
            "event": "APP.RUN_FINALIZED",
            "detail.overweightRejectedOk": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.ITEM_PLACED",
            "detail.overweight": true
          }
        },
        {
          "none": {
            "event": "APP.ITEM_HANDLED",
            "detail.overweight": true,
            "detail.disposition": {
              "ne": "REJECTED"
            }
          }
        },
        {
          "none": {
            "event": "APP.ITEM_HANDLED",
            "detail.overweight": true,
            "detail.disposition": {
              "exists": false
            }
          }
        }
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C8",
      "text": "Каждый входной товар получает ровно один терминальный исход: PACKED или REJECTED.",
      "check": "test",
      "why_check": "Для каждого товара ровно один раз пишется APP.ITEM_HANDLED с itemId, disposition и singleDisposition=true. Повторная обработка отмечается duplicateDisposition=true; недопустимый или отсутствующий исход — dispositionAllowed=false/отсутствием поля. Сводный флаг exactlyOneDispositionOk проверяет количество исходов по itemId.",
      "expect": [
        {
          "match": {
            "event": "APP.RUN_FINALIZED",
            "detail.exactlyOneDispositionOk": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.ITEM_HANDLED",
            "detail.singleDisposition": false
          }
        },
        {
          "none": {
            "event": "APP.ITEM_HANDLED",
            "detail.duplicateDisposition": true
          }
        },
        {
          "none": {
            "event": "APP.ITEM_HANDLED",
            "detail.dispositionAllowed": false
          }
        },
        {
          "none": {
            "event": "APP.ITEM_HANDLED",
            "detail.itemId": {
              "exists": false
            }
          }
        },
        {
          "none": {
            "event": "APP.ITEM_HANDLED",
            "detail.disposition": {
              "exists": false
            }
          }
        }
      ]
    },
    {
      "id": "C9",
      "text": "Товар не попадает одновременно в коробку и в rejected и не размещается повторно.",
      "check": "test",
      "why_check": "APP.ITEM_PLACED и APP.ITEM_REJECTED пишут duplicateDisposition=true при попытке второго исхода для уже обработанного itemId. У размещения всегда есть boxId, у отклонения — itemId и причина; сводный флаг exactlyOneDispositionOk подтверждает единственность исхода.",
      "expect": [
        {
          "none": {
            "event": "APP.ITEM_PLACED",
            "detail.duplicateDisposition": true
          }
        },
        {
          "none": {
            "event": "APP.ITEM_REJECTED",
            "detail.duplicateDisposition": true
          }
        },
        {
          "none": {
            "event": "APP.ITEM_PLACED",
            "detail.boxId": {
              "exists": false
            }
          }
        },
        {
          "none": {
            "event": "APP.ITEM_REJECTED",
            "detail.itemId": {
              "exists": false
            }
          }
        }
      ]
    }
  ]
}
>>>

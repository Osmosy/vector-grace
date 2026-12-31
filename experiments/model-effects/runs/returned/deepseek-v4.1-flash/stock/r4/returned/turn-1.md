<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 879, "completion_tokens": 10210, "total_tokens": 11089, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 6256}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00625785, "allowance": 0.00375471, "tokens": {"input": 879, "output": 10210, "reasoning": 6256, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Каждая успешная операция in увеличивает свободный остаток ровно на количество операции и не меняет резерв.",
      "check": "test",
      "why_check": "В логе для успешного in видны исходное и итоговое значения, дельты свободного и резервного остатков, а также флаг точности изменения.",
      "expect": [
        {
          "match": {
            "event": "APP.OP.IN",
            "detail.outcome": "applied",
            "detail.free_equals_before_plus_qty": true
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.OP.IN",
            "detail.outcome": "applied",
            "detail.free_delta": {"gt": 0}
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.OP.IN",
            "detail.outcome": "applied",
            "detail.free_equals_before_plus_qty": false
          }
        },
        {
          "none": {
            "event": "APP.OP.IN",
            "detail.outcome": "applied",
            "detail.free_delta": {"lte": 0}
          }
        },
        {
          "none": {
            "event": "APP.OP.IN",
            "detail.outcome": "applied",
            "detail.reserved_delta": {"ne": 0}
          }
        }
      ]
    },
    {
      "id": "C2",
      "text": "Операция in может создать ранее отсутствующий товар, и все исходные и поступившие товары присутствуют в итоговом stock.",
      "check": "test",
      "why_check": "Лог фиксирует создание товара при in и проверяет наличие всех исходных и поступивших SKU в итоговом stock.",
      "expect": [
        {
          "match": {
            "event": "APP.OP.IN",
            "detail.outcome": "applied",
            "detail.created": true
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.OUTPUT",
            "detail.stock_contains_all_initial_and_in_skus": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.OP.IN",
            "detail.outcome": "applied",
            "detail.created": true,
            "detail.free_delta": {"lte": 0}
          }
        },
        {
          "none": {
            "event": "APP.OUTPUT",
            "detail.stock_contains_all_initial_and_in_skus": false
          }
        }
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "Успешная операция out списывает ровно запрошенное количество только из свободного остатка, не затрагивает резерв и не делает свободный остаток отрицательным.",
      "check": "test",
      "why_check": "Лог успешного out содержит точность списания, дельту свободного и резервного остатков и итоговый свободный остаток.",
      "expect": [
        {
          "match": {
            "event": "APP.OP.OUT.OK",
            "detail.outcome": "applied",
            "detail.free_equals_before_minus_qty": true,
            "detail.reserved_delta": 0
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.OP.OUT.OK",
            "detail.outcome": "applied",
            "detail.free_delta": {"lt": 0},
            "detail.free_after": {"gte": 0}
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.OP.OUT.OK",
            "detail.free_equals_before_minus_qty": false
          }
        },
        {
          "none": {
            "event": "APP.OP.OUT.OK",
            "detail.free_after": {"lt": 0}
          }
        },
        {
          "none": {
            "event": "APP.OP.OUT.OK",
            "detail.reserved_delta": {"ne": 0}
          }
        }
      ]
    },
    {
      "id": "C4",
      "text": "Операция out может списать свободный остаток полностью до нуля.",
      "check": "test",
      "why_check": "В логе успешного out должен присутствовать случай с итоговым свободным остатком, равным нулю.",
      "expect": [
        {
          "match": {
            "event": "APP.OP.OUT.OK",
            "detail.outcome": "applied",
            "detail.free_after": 0
          },
          "min": 1
        }
      ]
    },
    {
      "id": "C5",
      "text": "Операция out при нехватке свободного остатка или отсутствии товара не проходит и ничего не меняет.",
      "check": "test",
      "why_check": "Лог содержит отдельные отказы с причинами insufficient_free и sku_not_found, нулевыми изменениями остатков и признаком отсутствия мутации.",
      "expect": [
        {
          "match": {
            "event": "APP.OP.OUT.FAIL",
            "detail.reason": "insufficient_free",
            "detail.mutated": false,
            "detail.free_delta": 0,
            "detail.reserved_delta": 0
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.OP.OUT.FAIL",
            "detail.reason": "sku_not_found",
            "detail.mutated": false,
            "detail.free_delta": 0,
            "detail.reserved_delta": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.OP.OUT.FAIL",
            "detail.mutated": true
          }
        },
        {
          "none": {
            "event": "APP.OP.OUT.FAIL",
            "detail.free_delta": {"ne": 0}
          }
        },
        {
          "none": {
            "event": "APP.OP.OUT.FAIL",
            "detail.reserved_delta": {"ne": 0}
          }
        }
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C6",
      "text": "Успешная операция reserve переносит ровно запрошенное количество из свободного остатка в резерв и не допускает отрицательных остатков.",
      "check": "test",
      "why_check": "Лог успешного reserve фиксирует противоположные дельты, точность переноса и неотрицательные итоговые остатки.",
      "expect": [
        {
          "match": {
            "event": "APP.OP.RESERVE.OK",
            "detail.outcome": "applied",
            "detail.transfer_exact": true,
            "detail.free_delta": {"lt": 0},
            "detail.reserved_delta": {"gt": 0}
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.OP.RESERVE.OK",
            "detail.outcome": "applied",
            "detail.free_after": {"gte": 0},
            "detail.reserved_after": {"gte": 0}
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.OP.RESERVE.OK",
            "detail.transfer_exact": false
          }
        },
        {
          "none": {
            "event": "APP.OP.RESERVE.OK",
            "detail.free_after": {"lt": 0}
          }
        },
        {
          "none": {
            "event": "APP.OP.RESERVE.OK",
            "detail.reserved_after": {"lt": 0}
          }
        }
      ]
    },
    {
      "id": "C7",
      "text": "Reserve не проходит при нехватке свободного остатка, отсутствии товара или уже действующем id, при этом ничего не меняется.",
      "check": "test",
      "why_check": "Лог содержит каждый предусмотренный случай отказа с точной причиной, нулевыми дельтами и признаком отсутствия мутации.",
      "expect": [
        {
          "match": {
            "event": "APP.OP.RESERVE.FAIL",
            "detail.reason": "insufficient_free",
            "detail.mutated": false,
            "detail.free_delta": 0,
            "detail.reserved_delta": 0
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.OP.RESERVE.FAIL",
            "detail.reason": "sku_not_found",
            "detail.mutated": false,
            "detail.free_delta": 0,
            "detail.reserved_delta": 0
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.OP.RESERVE.FAIL",
            "detail.reason": "reserve_id_already_active",
            "detail.mutated": false,
            "detail.free_delta": 0,
            "detail.reserved_delta": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.OP.RESERVE.FAIL",
            "detail.mutated": true
          }
        },
        {
          "none": {
            "event": "APP.OP.RESERVE.FAIL",
            "detail.free_delta": {"ne": 0}
          }
        },
        {
          "none": {
            "event": "APP.OP.RESERVE.FAIL",
            "detail.reserved_delta": {"ne": 0}
          }
        }
      ]
    },
    {
      "id": "C8",
      "text": "Успешная reserve никогда не создаёт резерв по уже действующему id и не делает свободный остаток отрицательным.",
      "check": "test",
      "why_check": "В логе успешных reserve состояние id до операции ложно, а итоговый свободный остаток неотрицателен.",
      "expect": [
        {
          "none": {
            "event": "APP.OP.RESERVE.OK",
            "detail.id_active_before": true
          }
        },
        {
          "none": {
            "event": "APP.OP.RESERVE.OK",
            "detail.free_after": {"lt": 0}
          }
        }
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C9",
      "text": "Успешная операция cancel возвращает ровно зарезервированное количество в свободный остаток и деактивирует резерв.",
      "check": "test",
      "why_check": "Лог cancel фиксирует действующий резерв до операции, его отсутствие после, точность обратного переноса и неотрицательные итоговые остатки.",
      "expect": [
        {
          "match": {
            "event": "APP.OP.CANCEL.OK",
            "detail.outcome": "applied",
            "detail.transfer_exact": true,
            "detail.id_active_before": true,
            "detail.id_active_after": false,
            "detail.free_delta": {"gt": 0},
            "detail.reserved_delta": {"lt": 0}
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.OP.CANCEL.OK",
            "detail.outcome": "applied",
            "detail.free_after": {"gte": 0},
            "detail.reserved_after": {"gte": 0}
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.OP.CANCEL.OK",
            "detail.transfer_exact": false
          }
        },
        {
          "none": {
            "event": "APP.OP.CANCEL.OK",
            "detail.id_active_after": true
          }
        },
        {
          "none": {
            "event": "APP.OP.CANCEL.OK",
            "detail.free_delta": {"lte": 0}
          }
        },
        {
          "none": {
            "event": "APP.OP.CANCEL.OK",
            "detail.reserved_delta": {"gte": 0}
          }
        }
      ]
    },
    {
      "id": "C10",
      "text": "Cancel без действующего резерва с указанным id не проходит и ничего не меняет.",
      "check": "test",
      "why_check": "Лог содержит отказ reserve_not_found_or_inactive с нулевыми дельтами и признаком отсутствия мутации.",
      "expect": [
        {
          "match": {
            "event": "APP.OP.CANCEL.FAIL",
            "detail.reason": "reserve_not_found_or_inactive",
            "detail.mutated": false,
            "detail.free_delta": 0,
            "detail.reserved_delta": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.OP.CANCEL.FAIL",
            "detail.mutated": true
          }
        },
        {
          "none": {
            "event": "APP.OP.CANCEL.FAIL",
            "detail.free_delta": {"ne": 0}
          }
        },
        {
          "none": {
            "event": "APP.OP.CANCEL.FAIL",
            "detail.reserved_delta": {"ne": 0}
          }
        }
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C11",
      "text": "Номер каждой непрошедшей операции присутствует в failed.",
      "check": "test",
      "why_check": "Для каждой операции лог содержит признак прохождения и признак включения её номера в итоговый failed, а также неотрицательный индекс.",
      "expect": [
        {
          "match": {
            "event": "APP.OP.RESULT",
            "detail.passed": false,
            "detail.listed_in_failed": true,
            "detail.op_index": {"gte": 0}
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.OP.RESULT",
            "detail.passed": false,
            "detail.listed_in_failed": false
          }
        },
        {
          "none": {
            "event": "APP.OP.RESULT",
            "detail.passed": false,
            "detail.op_index": {"lt": 0}
          }
        }
      ]
    },
    {
      "id": "C12",
      "text": "Номер каждой прошедшей операции отсутствует в failed.",
      "check": "test",
      "why_check": "Для успешных операций лог содержит признак прохождения и признак отсутствия в failed.",
      "expect": [
        {
          "match": {
            "event": "APP.OP.RESULT",
            "detail.passed": true,
            "detail.listed_in_failed": false,
            "detail.op_index": {"gte": 0}
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.OP.RESULT",
            "detail.passed": true,
            "detail.listed_in_failed": true
          }
        }
      ]
    },
    {
      "id": "C13",
      "text": "Итоговый failed содержит ровно номера непрошедших операций, номера уникальны, отсчёт начинается с нуля и порядок возрастает.",
      "check": "test",
      "why_check": "Итоговая запись лога фиксирует сопоставление failed с множеством отказов, уникальность, нулевую базу индексов и проверку возрастания порядка.",
      "expect": [
        {
          "match": {
            "event": "APP.OUTPUT",
            "detail.failed_matches_rejected_indices": true,
            "detail.failed_unique": true,
            "detail.failed_ascending": true,
            "detail.index_base": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.OUTPUT",
            "detail.failed_matches_rejected_indices": false
          }
        },
        {
          "none": {
            "event": "APP.OUTPUT",
            "detail.failed_unique": false
          }
        },
        {
          "none": {
            "event": "APP.OUTPUT",
            "detail.failed_ascending": false
          }
        },
        {
          "none": {
            "event": "APP.OUTPUT",
            "detail.index_base": {"ne": 0}
          }
        }
      ]
    }
  ]
}
>>>

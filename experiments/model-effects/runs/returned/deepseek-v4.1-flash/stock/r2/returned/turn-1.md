<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 879, "completion_tokens": 12805, "total_tokens": 13684, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 8528}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0156297, "allowance": 0.00937782, "tokens": {"input": 879, "output": 12805, "reasoning": 8528, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Каждая успешная операция in фиксируется в APP.IN.APPLIED с положительным приростом свободного остатка, равным количеству операции; операция in никогда не попадает в сбойные и не даёт отрицательного остатка.",
      "check": "test",
      "why_check": "Событие содержит фактический free_delta, флаг совпадения с qty и остаток после применения, поэтому проверка лога подтверждает увеличение свободного остатка именно операцией in.",
      "expect": [
        {
          "match": {
            "event": "APP.IN.APPLIED",
            "detail.free_delta": {"gt": 0},
            "detail.delta_matches_qty": true,
            "detail.free_after": {"gte": 0},
            "detail.index": {"gte": 0}
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.IN.APPLIED",
            "detail.free_delta": {"lte": 0}
          }
        },
        {
          "none": {
            "event": "APP.IN.APPLIED",
            "detail.delta_matches_qty": false
          }
        },
        {
          "none": {
            "event": "APP.OP.FAILED",
            "detail.op": "in"
          }
        }
      ]
    },
    {
      "id": "C2",
      "text": "Операция in для ранее отсутствовавшего товара создаёт товар с нулевого свободного остатка и увеличивает его положительным количеством.",
      "check": "test",
      "why_check": "В логе видно, что до операции SKU не существовал, free_before равен нулю, created_sku установлен, а free_after положителен.",
      "expect": [
        {
          "match": {
            "event": "APP.IN.APPLIED",
            "detail.sku_existed_before": false,
            "detail.created_sku": true,
            "detail.free_before": 0,
            "detail.free_after": {"gt": 0}
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.IN.APPLIED",
            "detail.sku_existed_before": false,
            "detail.created_sku": false
          }
        }
      ]
    },
    {
      "id": "C3",
      "text": "В итоговый stock попадают все товары, которые были в начале или пришли операцией in.",
      "check": "test",
      "why_check": "APP.STOCK.OUTPUT содержит запись о товаре в выдаче с допустимым происхождением, а итоговая сводка подтверждает, что ни один известный складской SKU не потерян.",
      "expect": [
        {
          "match": {
            "event": "APP.STOCK.OUTPUT",
            "detail.present": true,
            "detail.origin": {"in": ["initial", "incoming", "initial_and_incoming"]}
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.STOCK.OUTPUT",
            "detail.present": false
          }
        },
        {
          "match": {
            "event": "APP.FINAL.SUMMARY",
            "detail.all_known_skus_in_output": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.FINAL.SUMMARY",
            "detail.all_known_skus_in_output": false
          }
        }
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C4",
      "text": "Успешная операция out уменьшает только свободный остаток на своё количество и никогда не оставляет отрицательный свободный остаток или не трогает резерв.",
      "check": "test",
      "why_check": "APP.OUT.APPLIED фиксирует отрицательную дельту свободного остатка, её совпадение с qty, неотрицательный free_after и нулевую дельту резерва.",
      "expect": [
        {
          "match": {
            "event": "APP.OUT.APPLIED",
            "detail.free_delta": {"lt": 0},
            "detail.delta_matches_negative_qty": true,
            "detail.free_after": {"gte": 0},
            "detail.reserved_delta": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.OUT.APPLIED",
            "detail.free_delta": {"gte": 0}
          }
        },
        {
          "none": {
            "event": "APP.OUT.APPLIED",
            "detail.free_after": {"lt": 0}
          }
        },
        {
          "none": {
            "event": "APP.OUT.APPLIED",
            "detail.reserved_delta": {"ne": 0}
          }
        }
      ]
    },
    {
      "id": "C5",
      "text": "Операция out может списать свободный остаток полностью до нуля.",
      "check": "test",
      "why_check": "В логе есть успешная операция out, после которой free_after равен нулю, то есть граничный случай разрешён.",
      "expect": [
        {
          "match": {
            "event": "APP.OUT.APPLIED",
            "detail.free_after": 0,
            "detail.free_delta": {"lt": 0},
            "detail.delta_matches_negative_qty": true
          },
          "min": 1
        }
      ]
    },
    {
      "id": "C6",
      "text": "Операция out при нехватке свободного остатка завершается сбоем и не изменяет состояние склада.",
      "check": "test",
      "why_check": "Запись APP.OP.FAILED с причиной insufficient_free и state_changed=false показывает, что списание отклонено без мутации остатков.",
      "expect": [
        {
          "match": {
            "event": "APP.OP.FAILED",
            "detail.op": "out",
            "detail.reason": "insufficient_free",
            "detail.state_changed": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.OP.FAILED",
            "detail.op": "out",
            "detail.reason": "insufficient_free",
            "detail.state_changed": true
          }
        }
      ]
    },
    {
      "id": "C7",
      "text": "Операция out для отсутствующего товара завершается сбоем и не изменяет состояние склада.",
      "check": "test",
      "why_check": "Запись APP.OP.FAILED с причиной missing_sku и state_changed=false подтверждает отказ без создания или изменения товара.",
      "expect": [
        {
          "match": {
            "event": "APP.OP.FAILED",
            "detail.op": "out",
            "detail.reason": "missing_sku",
            "detail.state_changed": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.OP.FAILED",
            "detail.op": "out",
            "detail.reason": "missing_sku",
            "detail.state_changed": true
          }
        }
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C8",
      "text": "Успешная резервация переносит количество из свободного остатка в резерв без отрицательных остатков.",
      "check": "test",
      "why_check": "APP.RESERVE.APPLIED фиксирует отрицательную дельту free, положительную дельту reserved, совпадение обеих дельт с количеством и неотрицательные остатки после операции.",
      "expect": [
        {
          "match": {
            "event": "APP.RESERVE.APPLIED",
            "detail.free_delta": {"lt": 0},
            "detail.reserved_delta": {"gt": 0},
            "detail.free_delta_matches_negative_qty": true,
            "detail.reserved_delta_matches_qty": true,
            "detail.free_after": {"gte": 0},
            "detail.reserved_after": {"gte": 0}
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.RESERVE.APPLIED",
            "detail.free_delta": {"gte": 0}
          }
        },
        {
          "none": {
            "event": "APP.RESERVE.APPLIED",
            "detail.reserved_delta": {"lte": 0}
          }
        },
        {
          "none": {
            "event": "APP.RESERVE.APPLIED",
            "detail.free_after": {"lt": 0}
          }
        }
      ]
    },
    {
      "id": "C9",
      "text": "Резервация при нехватке свободного остатка не проходит и ничего не меняет.",
      "check": "test",
      "why_check": "APP.OP.FAILED с причиной insufficient_free и state_changed=false доказывает отказ без переноса остатка в резерв.",
      "expect": [
        {
          "match": {
            "event": "APP.OP.FAILED",
            "detail.op": "reserve",
            "detail.reason": "insufficient_free",
            "detail.state_changed": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.OP.FAILED",
            "detail.op": "reserve",
            "detail.reason": "insufficient_free",
            "detail.state_changed": true
          }
        }
      ]
    },
    {
      "id": "C10",
      "text": "Резервация отсутствующего товара не проходит и ничего не меняет.",
      "check": "test",
      "why_check": "APP.OP.FAILED с причиной missing_sku и state_changed=false фиксирует отказ без создания товара или резерва.",
      "expect": [
        {
          "match": {
            "event": "APP.OP.FAILED",
            "detail.op": "reserve",
            "detail.reason": "missing_sku",
            "detail.state_changed": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.OP.FAILED",
            "detail.op": "reserve",
            "detail.reason": "missing_sku",
            "detail.state_changed": true
          }
        }
      ]
    },
    {
      "id": "C11",
      "text": "Повторная резервация с уже действующим id не проходит и ничего не меняет.",
      "check": "test",
      "why_check": "APP.OP.FAILED с причиной duplicate_active_id и state_changed=false показывает, что действующий резерв не перезаписан и остатки не изменены; успешных APPLIED с признаком дубликата нет.",
      "expect": [
        {
          "match": {
            "event": "APP.OP.FAILED",
            "detail.op": "reserve",
            "detail.reason": "duplicate_active_id",
            "detail.state_changed": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.OP.FAILED",
            "detail.op": "reserve",
            "detail.reason": "duplicate_active_id",
            "detail.state_changed": true
          }
        },
        {
          "none": {
            "event": "APP.RESERVE.APPLIED",
            "detail.active_id_was_duplicate": true
          }
        }
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C12",
      "text": "Успешная отмена возвращает весь резерв в свободный остаток, снимает действующий резерв и не допускает отрицательных остатков.",
      "check": "test",
      "why_check": "APP.CANCEL.APPLIED фиксирует найденный активный резерв, положительную дельту free, отрицательную дельту reserved, их совпадение по количеству, снятие резерва и неотрицательные остатки.",
      "expect": [
        {
          "match": {
            "event": "APP.CANCEL.APPLIED",
            "detail.active_reservation_found": true,
            "detail.reservation_removed": true,
            "detail.free_delta": {"gt": 0},
            "detail.reserved_delta": {"lt": 0},
            "detail.free_delta_matches_qty": true,
            "detail.reserved_delta_matches_negative_qty": true,
            "detail.free_after": {"gte": 0},
            "detail.reserved_after": {"gte": 0}
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.CANCEL.APPLIED",
            "detail.active_reservation_found": false
          }
        },
        {
          "none": {
            "event": "APP.CANCEL.APPLIED",
            "detail.free_delta": {"lte": 0}
          }
        },
        {
          "none": {
            "event": "APP.CANCEL.APPLIED",
            "detail.reserved_delta": {"gte": 0}
          }
        }
      ]
    },
    {
      "id": "C13",
      "text": "Отмена без действующего резерва с указанным id не проходит и ничего не меняет.",
      "check": "test",
      "why_check": "APP.OP.FAILED с причиной no_active_reservation и state_changed=false подтверждает отказ; успешных отмен без найденного активного резерва нет.",
      "expect": [
        {
          "match": {
            "event": "APP.OP.FAILED",
            "detail.op": "cancel",
            "detail.reason": "no_active_reservation",
            "detail.state_changed": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.OP.FAILED",
            "detail.op": "cancel",
            "detail.reason": "no_active_reservation",
            "detail.state_changed": true
          }
        },
        {
          "none": {
            "event": "APP.CANCEL.APPLIED",
            "detail.active_reservation_found": false
          }
        }
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C14",
      "text": "Каждая непрошедшая операция имеет неотрицательный индекс и помечена как включённая в итоговый failed.",
      "check": "test",
      "why_check": "APP.OP.RESULT для сбойной операции содержит success=false, listed_in_failed=true и её индекс; отсутствие записи с listed_in_failed=false доказывает включение всех сбоев.",
      "expect": [
        {
          "match": {
            "event": "APP.OP.RESULT",
            "detail.success": false,
            "detail.listed_in_failed": true,
            "detail.index": {"gte": 0}
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.OP.RESULT",
            "detail.success": false,
            "detail.listed_in_failed": false
          }
        }
      ]
    },
    {
      "id": "C15",
      "text": "Ни одна прошедшая операция не помечается как включённая в итоговый failed.",
      "check": "test",
      "why_check": "Все успешные APP.OP.RESULT имеют listed_in_failed=false; запрет сочетания success=true и listed_in_failed=true доказывает исключение успешных номеров из failed.",
      "expect": [
        {
          "match": {
            "event": "APP.OP.RESULT",
            "detail.success": true,
            "detail.listed_in_failed": false,
            "detail.index": {"gte": 0}
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.OP.RESULT",
            "detail.success": true,
            "detail.listed_in_failed": true
          }
        }
      ]
    },
    {
      "id": "C16",
      "text": "Итоговый failed содержит ровно номера сбойных операций, без повторов, в строго возрастающем порядке и с нулевой нумерацией позиций операций.",
      "check": "test",
      "why_check": "Итоговая сводка вычисляет и фиксирует уникальность, сортировку, точное соответствие результатам операций, количество результатов и соответствие индексов нумерованным с нуля позициям; запрет ложных значений этих проверок гарантирует корректный failed.",
      "expect": [
        {
          "match": {
            "event": "APP.FINAL.SUMMARY",
            "detail.failed_unique": true,
            "detail.failed_sorted_ascending": true,
            "detail.failed_matches_results": true,
            "detail.result_count_matches_ops": true,
            "detail.result_indexes_unique": true,
            "detail.indexes_are_zero_based_positions": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.FINAL.SUMMARY",
            "detail.failed_unique": false
          }
        },
        {
          "none": {
            "event": "APP.FINAL.SUMMARY",
            "detail.failed_sorted_ascending": false
          }
        },
        {
          "none": {
            "event": "APP.FINAL.SUMMARY",
            "detail.failed_matches_results": false
          }
        },
        {
          "none": {
            "event": "APP.FINAL.SUMMARY",
            "detail.result_count_matches_ops": false
          }
        },
        {
          "none": {
            "event": "APP.FINAL.SUMMARY",
            "detail.result_indexes_unique": false
          }
        },
        {
          "none": {
            "event": "APP.FINAL.SUMMARY",
            "detail.indexes_are_zero_based_positions": false
          }
        }
      ]
    }
  ]
}
>>>

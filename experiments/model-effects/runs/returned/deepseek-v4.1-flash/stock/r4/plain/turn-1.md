<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 879, "completion_tokens": 13185, "total_tokens": 14064, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 9318}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00804285, "allowance": 0.00482571, "tokens": {"input": 879, "output": 13185, "reasoning": 9318, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Успешная операция in логируется событием APP.OP_SUCCEEDED с op=in, положительным изменением свободного остатка, неизменным резервом и подтверждением, что изменение равно количеству операции.",
      "check": "test",
      "why_check": "Событие фиксирует переход остатка после успешной операции; отсутствие записей с неположительным приростом или изменённым резервом исключает неверное применение in.",
      "expect": [
        {
          "match": {
            "event": "APP.OP_SUCCEEDED",
            "detail.op": "in",
            "detail.free_delta": {"gt": 0},
            "detail.reserved_delta": 0,
            "detail.qty_delta_match": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.OP_SUCCEEDED",
            "detail.op": "in",
            "detail.free_delta": {"lte": 0}
          }
        },
        {
          "none": {
            "event": "APP.OP_SUCCEEDED",
            "detail.op": "in",
            "detail.reserved_delta": {"ne": 0}
          }
        },
        {
          "none": {
            "event": "APP.OP_SUCCEEDED",
            "detail.op": "in",
            "detail.qty_delta_match": false
          }
        },
        {
          "none": {
            "event": "APP.OP_SUCCEEDED",
            "detail.op": "in",
            "detail.qty_delta_match": {"exists": false}
          }
        }
      ]
    },
    {
      "id": "C2",
      "text": "Операция in для ранее отсутствовавшего SKU создаёт товар: в логе есть успешная in с признаком sku_created=true и положительным приростом свободного остатка.",
      "check": "test",
      "why_check": "Признак создания SKU и положительный free_delta показывают, что отсутствие товара не мешает in и новый товар появляется в остатках.",
      "expect": [
        {
          "match": {
            "event": "APP.OP_SUCCEEDED",
            "detail.op": "in",
            "detail.sku_created": true,
            "detail.free_delta": {"gt": 0}
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.OP_SUCCEEDED",
            "detail.op": "in",
            "detail.sku_created": {"exists": false}
          }
        }
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "Успешная операция out уменьшает только свободный остаток на величину операции и никогда не оставляет его отрицательным.",
      "check": "test",
      "why_check": "Событие успешной out содержит отрицательный free_delta, нулевой reserved_delta и неотрицательный free_after; запрещающие условия исключают списание из резерва и уход остатка ниже нуля.",
      "expect": [
        {
          "match": {
            "event": "APP.OP_SUCCEEDED",
            "detail.op": "out",
            "detail.free_delta": {"lt": 0},
            "detail.reserved_delta": 0,
            "detail.free_after": {"gte": 0},
            "detail.qty_delta_match": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.OP_SUCCEEDED",
            "detail.op": "out",
            "detail.free_delta": {"gte": 0}
          }
        },
        {
          "none": {
            "event": "APP.OP_SUCCEEDED",
            "detail.op": "out",
            "detail.reserved_delta": {"ne": 0}
          }
        },
        {
          "none": {
            "event": "APP.OP_SUCCEEDED",
            "detail.op": "out",
            "detail.free_after": {"lt": 0}
          }
        },
        {
          "none": {
            "event": "APP.OP_SUCCEEDED",
            "detail.op": "out",
            "detail.qty_delta_match": false
          }
        }
      ]
    },
    {
      "id": "C4",
      "text": "Свободный остаток можно списать полностью: в логе присутствует успешная out, после которой free_after=0.",
      "check": "test",
      "why_check": "Нулевой итоговый свободный остаток у успешной out доказывает допустимость списания всего остатка, а запрет отрицательного free_after сохраняет границу.",
      "expect": [
        {
          "match": {
            "event": "APP.OP_SUCCEEDED",
            "detail.op": "out",
            "detail.free_after": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.OP_SUCCEEDED",
            "detail.op": "out",
            "detail.free_after": {"lt": 0}
          }
        }
      ]
    },
    {
      "id": "C5",
      "text": "Неуспешная out из-за нехватки свободного остатка или отсутствия SKU логируется как APP.OP_FAILED с соответствующим reason и state_changed=false; ни одна неуспешная out не меняет состояние.",
      "check": "test",
      "why_check": "Отдельные записи о двух причинах отказа и признак отсутствия изменения состояния показывают, что операция отклонена без побочных эффектов.",
      "expect": [
        {
          "match": {
            "event": "APP.OP_FAILED",
            "detail.op": "out",
            "detail.reason": "insufficient_free",
            "detail.state_changed": false
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.OP_FAILED",
            "detail.op": "out",
            "detail.reason": "sku_missing",
            "detail.state_changed": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.OP_FAILED",
            "detail.op": "out",
            "detail.state_changed": true
          }
        }
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C6",
      "text": "Успешная reserve переносит количество из свободного остатка в резерв: free_delta отрицателен, reserved_delta положителен, соответствие количеству подтверждено, free_after не отрицателен.",
      "check": "test",
      "why_check": "Одновременные противоположные изменения free и reserved с проверкой величины показывают именно перенос, а запрещающие условия исключают резерв без списания из free или отрицательный free.",
      "expect": [
        {
          "match": {
            "event": "APP.OP_SUCCEEDED",
            "detail.op": "reserve",
            "detail.free_delta": {"lt": 0},
            "detail.reserved_delta": {"gt": 0},
            "detail.free_after": {"gte": 0},
            "detail.qty_delta_match": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.OP_SUCCEEDED",
            "detail.op": "reserve",
            "detail.free_delta": {"gte": 0}
          }
        },
        {
          "none": {
            "event": "APP.OP_SUCCEEDED",
            "detail.op": "reserve",
            "detail.reserved_delta": {"lte": 0}
          }
        },
        {
          "none": {
            "event": "APP.OP_SUCCEEDED",
            "detail.op": "reserve",
            "detail.free_after": {"lt": 0}
          }
        },
        {
          "none": {
            "event": "APP.OP_SUCCEEDED",
            "detail.op": "reserve",
            "detail.qty_delta_match": false
          }
        }
      ]
    },
    {
      "id": "C7",
      "text": "reserve отклоняется при нехватке свободного остатка, отсутствии SKU и уже действующем id резерва; каждая такая попытка видна как APP.OP_FAILED с одной из трёх причин и state_changed=false.",
      "check": "test",
      "why_check": "В логе должны присутствовать отказы по всем трём недопустимым условиям, а запрет state_changed=true доказывает, что отклонённая reserve ничего не меняет.",
      "expect": [
        {
          "match": {
            "event": "APP.OP_FAILED",
            "detail.op": "reserve",
            "detail.reason": "insufficient_free",
            "detail.state_changed": false
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.OP_FAILED",
            "detail.op": "reserve",
            "detail.reason": "sku_missing",
            "detail.state_changed": false
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.OP_FAILED",
            "detail.op": "reserve",
            "detail.reason": "duplicate_reservation_id",
            "detail.state_changed": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.OP_FAILED",
            "detail.op": "reserve",
            "detail.state_changed": true
          }
        }
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C8",
      "text": "Успешная cancel возвращает тот же резерв в свободный остаток: free_delta положителен, reserved_delta отрицателен, returned_qty положителен и совпадает с изменениями остатков.",
      "check": "test",
      "why_check": "Противоположные изменения free и reserved и подтверждение соответствия возвращённого количества доказывают перенос из резерва обратно в свободный остаток.",
      "expect": [
        {
          "match": {
            "event": "APP.OP_SUCCEEDED",
            "detail.op": "cancel",
            "detail.free_delta": {"gt": 0},
            "detail.reserved_delta": {"lt": 0},
            "detail.returned_qty": {"gt": 0},
            "detail.qty_delta_match": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.OP_SUCCEEDED",
            "detail.op": "cancel",
            "detail.free_delta": {"lte": 0}
          }
        },
        {
          "none": {
            "event": "APP.OP_SUCCEEDED",
            "detail.op": "cancel",
            "detail.reserved_delta": {"gte": 0}
          }
        },
        {
          "none": {
            "event": "APP.OP_SUCCEEDED",
            "detail.op": "cancel",
            "detail.returned_qty": {"lte": 0}
          }
        },
        {
          "none": {
            "event": "APP.OP_SUCCEEDED",
            "detail.op": "cancel",
            "detail.qty_delta_match": false
          }
        }
      ]
    },
    {
      "id": "C9",
      "text": "cancel без действующего резерва с указанным id отклоняется событием APP.OP_FAILED с reason=reservation_not_found и state_changed=false.",
      "check": "test",
      "why_check": "Отказ с фиксированной причиной показывает обработку отсутствующего или уже закрытого резерва, а state_changed=false — отсутствие возврата средств.",
      "expect": [
        {
          "match": {
            "event": "APP.OP_FAILED",
            "detail.op": "cancel",
            "detail.reason": "reservation_not_found",
            "detail.state_changed": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.OP_FAILED",
            "detail.op": "cancel",
            "detail.state_changed": true
          }
        }
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C10",
      "text": "Каждая отклонённая операция имеет признак detail.in_failed=true, а каждая успешная — detail.in_failed=false; у всех записей есть неотрицательный номер операции.",
      "check": "test",
      "why_check": "Общие события результата каждой операции позволяют проверить членство именно непрошедших операций в failed и отсутствие там прошедших; неотрицательный op_index обеспечивает нумерацию.",
      "expect": [
        {
          "match": {
            "event": "APP.OP_FAILED",
            "detail.in_failed": true,
            "detail.op_index": {"gte": 0}
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.OP_FAILED",
            "detail.in_failed": false
          }
        },
        {
          "none": {
            "event": "APP.OP_FAILED",
            "detail.in_failed": {"exists": false}
          }
        },
        {
          "none": {
            "event": "APP.OP_FAILED",
            "detail.op_index": {"lt": 0}
          }
        },
        {
          "none": {
            "event": "APP.OP_FAILED",
            "detail.op_index": {"exists": false}
          }
        },
        {
          "match": {
            "event": "APP.OP_SUCCEEDED",
            "detail.in_failed": false,
            "detail.op_index": {"gte": 0}
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.OP_SUCCEEDED",
            "detail.in_failed": true
          }
        },
        {
          "none": {
            "event": "APP.OP_SUCCEEDED",
            "detail.in_failed": {"exists": false}
          }
        },
        {
          "none": {
            "event": "APP.OP_SUCCEEDED",
            "detail.op_index": {"lt": 0}
          }
        },
        {
          "none": {
            "event": "APP.OP_SUCCEEDED",
            "detail.op_index": {"exists": false}
          }
        }
      ]
    },
    {
      "id": "C11",
      "text": "Итоговая запись APP.RESULT_SUMMARY подтверждает нумерацию с нуля, что failed содержит ровно номера отклонённых операций и не содержит успешных, а номера failed строго возрастают и уникальны.",
      "check": "test",
      "why_check": "Сводная запись строится по фактическому выходному failed и содержит проверяемые признаки состава, базы нумерации и порядка; запрещающие условия исключают ложные или отсутствующие признаки.",
      "expect": [
        {
          "match": {
            "event": "APP.RESULT_SUMMARY",
            "detail.index_base": 0,
            "detail.failed_set_equals_rejected": true,
            "detail.success_set_excluded": true,
            "detail.failed_order_ascending": true,
            "detail.failed_indexes_unique": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.RESULT_SUMMARY",
            "detail.index_base": {"ne": 0}
          }
        },
        {
          "none": {
            "event": "APP.RESULT_SUMMARY",
            "detail.failed_set_equals_rejected": false
          }
        },
        {
          "none": {
            "event": "APP.RESULT_SUMMARY",
            "detail.success_set_excluded": false
          }
        },
        {
          "none": {
            "event": "APP.RESULT_SUMMARY",
            "detail.failed_order_ascending": false
          }
        },
        {
          "none": {
            "event": "APP.RESULT_SUMMARY",
            "detail.failed_indexes_unique": false
          }
        },
        {
          "none": {
            "event": "APP.RESULT_SUMMARY",
            "detail.failed_order_ascending": {"exists": false}
          }
        }
      ]
    }
  ]
}
>>>

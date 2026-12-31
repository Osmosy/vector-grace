<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 879, "completion_tokens": 14643, "total_tokens": 15522, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 0, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 9723, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0178353, "allowance": 0.01070118, "tokens": {"input": 879, "output": 14643, "reasoning": 9723, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Успешный in увеличивает свободный остаток ровно на количество операции, не меняя резерв.",
      "check": "test",
      "why_check": "В записи APP.OP_RESULT видны изменение свободного остатка и признак совпадения изменений с qty; запрещены успешные in без положительного увеличения или с неверным изменением.",
      "expect": [
        {
          "match": {
            "event": "APP.OP_RESULT",
            "detail.op": "in",
            "detail.ok": true,
            "detail.free_delta": {"gt": 0},
            "detail.deltas_match_qty": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.OP_RESULT",
            "detail.op": "in",
            "detail.ok": true,
            "detail.free_delta": {"lte": 0}
          }
        },
        {
          "none": {
            "event": "APP.OP_RESULT",
            "detail.op": "in",
            "detail.ok": true,
            "detail.deltas_match_qty": false
          }
        }
      ]
    },
    {
      "id": "C2",
      "text": "Операция in может создать товар, которого раньше не было.",
      "check": "test",
      "why_check": "Для поступления нового товара в логе появляется успешная запись с sku_exists=false и sku_created=true.",
      "expect": [
        {
          "match": {
            "event": "APP.OP_RESULT",
            "detail.op": "in",
            "detail.ok": true,
            "detail.sku_exists": false,
            "detail.sku_created": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.OP_RESULT",
            "detail.op": "in",
            "detail.ok": true,
            "detail.sku_exists": false,
            "detail.sku_created": false
          }
        }
      ]
    },
    {
      "id": "C3",
      "text": "Операция in не имеет условия отказа и всегда проходит.",
      "check": "test",
      "why_check": "Ни одна запись in не должна иметь ok=false.",
      "expect": [
        {
          "none": {
            "event": "APP.OP_RESULT",
            "detail.op": "in",
            "detail.ok": false
          }
        }
      ]
    },
    {
      "id": "C4",
      "text": "В итоговом stock присутствуют все товары, которые были в начале или поступили, включая товары с нулевым остатком.",
      "check": "test",
      "why_check": "Итоговая сводка фиксирует сохранение всех встреченных SKU и корректность формы stock; противоречащие значения запрещены.",
      "expect": [
        {
          "match": {
            "event": "APP.RUN_SUMMARY",
            "detail.stock_preserves_seen_skus": true,
            "detail.output_stock_shape_valid": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.RUN_SUMMARY",
            "detail.stock_preserves_seen_skus": false
          }
        },
        {
          "none": {
            "event": "APP.RUN_SUMMARY",
            "detail.output_stock_shape_valid": false
          }
        }
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C5",
      "text": "Успешный out уменьшает только свободный остаток ровно на qty и не меняет резерв.",
      "check": "test",
      "why_check": "Успешная запись out содержит отрицательное изменение free, нулевое изменение reserved и подтверждение соответствия qty; обратные случаи запрещены.",
      "expect": [
        {
          "match": {
            "event": "APP.OP_RESULT",
            "detail.op": "out",
            "detail.ok": true,
            "detail.free_delta": {"lt": 0},
            "detail.reserved_delta": 0,
            "detail.deltas_match_qty": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.OP_RESULT",
            "detail.op": "out",
            "detail.ok": true,
            "detail.free_delta": {"gte": 0}
          }
        },
        {
          "none": {
            "event": "APP.OP_RESULT",
            "detail.op": "out",
            "detail.ok": true,
            "detail.reserved_delta": {"ne": 0}
          }
        },
        {
          "none": {
            "event": "APP.OP_RESULT",
            "detail.op": "out",
            "detail.ok": true,
            "detail.deltas_match_qty": false
          }
        }
      ]
    },
    {
      "id": "C6",
      "text": "Успешный out может довести свободный остаток ровно до нуля, но не ниже нуля.",
      "check": "test",
      "why_check": "В логе есть успешный out с free_after=0, и нет успешного out с отрицательным free_after.",
      "expect": [
        {
          "match": {
            "event": "APP.OP_RESULT",
            "detail.op": "out",
            "detail.ok": true,
            "detail.free_after": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.OP_RESULT",
            "detail.op": "out",
            "detail.ok": true,
            "detail.free_after": {"lt": 0}
          }
        }
      ]
    },
    {
      "id": "C7",
      "text": "out при недостатке свободного остатка не проходит.",
      "check": "test",
      "why_check": "Недостаток фиксируется записью ok=false с причиной insufficient_free; успешный out при had_enough_free=false невозможен.",
      "expect": [
        {
          "match": {
            "event": "APP.OP_RESULT",
            "detail.op": "out",
            "detail.ok": false,
            "detail.reason": "insufficient_free",
            "detail.stock_changed": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.OP_RESULT",
            "detail.op": "out",
            "detail.ok": true,
            "detail.had_enough_free": false
          }
        }
      ]
    },
    {
      "id": "C8",
      "text": "out отсутствующего товара не проходит.",
      "check": "test",
      "why_check": "Отсутствие товара фиксируется записью ok=false с причиной sku_not_found; успешный out при sku_exists=false запрещён.",
      "expect": [
        {
          "match": {
            "event": "APP.OP_RESULT",
            "detail.op": "out",
            "detail.ok": false,
            "detail.reason": "sku_not_found",
            "detail.stock_changed": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.OP_RESULT",
            "detail.op": "out",
            "detail.ok": true,
            "detail.sku_exists": false
          }
        }
      ]
    },
    {
      "id": "C9",
      "text": "Непрошедший out не меняет остатки.",
      "check": "test",
      "why_check": "Ни одна запись неуспешного out не может одновременно сообщать stock_changed=true.",
      "expect": [
        {
          "none": {
            "event": "APP.OP_RESULT",
            "detail.op": "out",
            "detail.ok": false,
            "detail.stock_changed": true
          }
        }
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C10",
      "text": "Успешный reserve переносит ровно qty из свободного остатка в резерв и активирует новый id.",
      "check": "test",
      "why_check": "Успешная запись reserve показывает отрицательную дельту free, положительную дельту reserved, неактивный до операции и активный после неё id, а также точное совпадение с qty; нарушения запрещены.",
      "expect": [
        {
          "match": {
            "event": "APP.OP_RESULT",
            "detail.op": "reserve",
            "detail.ok": true,
            "detail.free_delta": {"lt": 0},
            "detail.reserved_delta": {"gt": 0},
            "detail.id_active_before": false,
            "detail.id_active_after": true,
            "detail.deltas_match_qty": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.OP_RESULT",
            "detail.op": "reserve",
            "detail.ok": true,
            "detail.free_delta": {"gte": 0}
          }
        },
        {
          "none": {
            "event": "APP.OP_RESULT",
            "detail.op": "reserve",
            "detail.ok": true,
            "detail.reserved_delta": {"lte": 0}
          }
        },
        {
          "none": {
            "event": "APP.OP_RESULT",
            "detail.op": "reserve",
            "detail.ok": true,
            "detail.id_active_before": true
          }
        },
        {
          "none": {
            "event": "APP.OP_RESULT",
            "detail.op": "reserve",
            "detail.ok": true,
            "detail.id_active_after": false
          }
        },
        {
          "none": {
            "event": "APP.OP_RESULT",
            "detail.op": "reserve",
            "detail.ok": true,
            "detail.deltas_match_qty": false
          }
        }
      ]
    },
    {
      "id": "C11",
      "text": "reserve при недостатке свободного остатка не проходит.",
      "check": "test",
      "why_check": "Отказ фиксируется как insufficient_free без изменения остатков; успешный reserve при had_enough_free=false запрещён.",
      "expect": [
        {
          "match": {
            "event": "APP.OP_RESULT",
            "detail.op": "reserve",
            "detail.ok": false,
            "detail.reason": "insufficient_free",
            "detail.stock_changed": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.OP_RESULT",
            "detail.op": "reserve",
            "detail.ok": true,
            "detail.had_enough_free": false
          }
        }
      ]
    },
    {
      "id": "C12",
      "text": "reserve отсутствующего товара не проходит.",
      "check": "test",
      "why_check": "Отказ фиксируется как sku_not_found без изменения остатков; успешный reserve при sku_exists=false запрещён.",
      "expect": [
        {
          "match": {
            "event": "APP.OP_RESULT",
            "detail.op": "reserve",
            "detail.ok": false,
            "detail.reason": "sku_not_found",
            "detail.stock_changed": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.OP_RESULT",
            "detail.op": "reserve",
            "detail.ok": true,
            "detail.sku_exists": false
          }
        }
      ]
    },
    {
      "id": "C13",
      "text": "reserve с уже действующим id не проходит.",
      "check": "test",
      "why_check": "Повторный активный id фиксируется причиной duplicate_active_reservation без изменения остатков; успешный reserve при id_active_before=true запрещён.",
      "expect": [
        {
          "match": {
            "event": "APP.OP_RESULT",
            "detail.op": "reserve",
            "detail.ok": false,
            "detail.reason": "duplicate_active_reservation",
            "detail.id_active_before": true,
            "detail.stock_changed": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.OP_RESULT",
            "detail.op": "reserve",
            "detail.ok": true,
            "detail.id_active_before": true
          }
        }
      ]
    },
    {
      "id": "C14",
      "text": "Непрошедший reserve не меняет ни свободный остаток, ни резерв.",
      "check": "test",
      "why_check": "Ни одна запись неуспешного reserve не может сообщать stock_changed=true.",
      "expect": [
        {
          "none": {
            "event": "APP.OP_RESULT",
            "detail.op": "reserve",
            "detail.ok": false,
            "detail.stock_changed": true
          }
        }
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C15",
      "text": "Успешный cancel возвращает ровно зарезервированное количество в свободный остаток и снимает активность id.",
      "check": "test",
      "why_check": "Успешная запись cancel содержит положительную дельту free, отрицательную дельту reserved, активный до и неактивный после id и совпадение изменений с количеством резерва; нарушения запрещены.",
      "expect": [
        {
          "match": {
            "event": "APP.OP_RESULT",
            "detail.op": "cancel",
            "detail.ok": true,
            "detail.free_delta": {"gt": 0},
            "detail.reserved_delta": {"lt": 0},
            "detail.id_active_before": true,
            "detail.id_active_after": false,
            "detail.deltas_match_qty": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.OP_RESULT",
            "detail.op": "cancel",
            "detail.ok": true,
            "detail.free_delta": {"lte": 0}
          }
        },
        {
          "none": {
            "event": "APP.OP_RESULT",
            "detail.op": "cancel",
            "detail.ok": true,
            "detail.reserved_delta": {"gte": 0}
          }
        },
        {
          "none": {
            "event": "APP.OP_RESULT",
            "detail.op": "cancel",
            "detail.ok": true,
            "detail.id_active_before": false
          }
        },
        {
          "none": {
            "event": "APP.OP_RESULT",
            "detail.op": "cancel",
            "detail.ok": true,
            "detail.id_active_after": true
          }
        },
        {
          "none": {
            "event": "APP.OP_RESULT",
            "detail.op": "cancel",
            "detail.ok": true,
            "detail.deltas_match_qty": false
          }
        }
      ]
    },
    {
      "id": "C16",
      "text": "cancel без действующего резерва с указанным id не проходит.",
      "check": "test",
      "why_check": "Отказ фиксируется причиной no_active_reservation без изменения остатков.",
      "expect": [
        {
          "match": {
            "event": "APP.OP_RESULT",
            "detail.op": "cancel",
            "detail.ok": false,
            "detail.reason": "no_active_reservation",
            "detail.stock_changed": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.OP_RESULT",
            "detail.op": "cancel",
            "detail.ok": true,
            "detail.id_active_before": false
          }
        }
      ]
    },
    {
      "id": "C17",
      "text": "Непрошедший cancel не меняет остатки.",
      "check": "test",
      "why_check": "Ни одна запись неуспешного cancel не может сообщать stock_changed=true.",
      "expect": [
        {
          "none": {
            "event": "APP.OP_RESULT",
            "detail.op": "cancel",
            "detail.ok": false,
            "detail.stock_changed": true
          }
        }
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C18",
      "text": "Каждая входная операция получает запись результата со своим индексом от нуля.",
      "check": "test",
      "why_check": "Итоговая сводка подтверждает равенство числа записей числу операций и соответствие индексов позициям входа; отрицательные индексы и противоречащие признаки запрещены.",
      "expect": [
        {
          "match": {
            "event": "APP.RUN_SUMMARY",
            "detail.results_count_matches_ops": true,
            "detail.indices_match_input_positions": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.RUN_SUMMARY",
            "detail.results_count_matches_ops": false
          }
        },
        {
          "none": {
            "event": "APP.RUN_SUMMARY",
            "detail.indices_match_input_positions": false
          }
        },
        {
          "none": {
            "event": "APP.OP_RESULT",
            "detail.index": {"lt": 0}
          }
        }
      ]
    },
    {
      "id": "C19",
      "text": "Номер каждой непрошедшей операции включается в failed.",
      "check": "test",
      "why_check": "У непрошедших записей ok=false и in_failed=true; записи с ok=false и in_failed=false запрещены, а сводка подтверждает полноту включения.",
      "expect": [
        {
          "match": {
            "event": "APP.OP_RESULT",
            "detail.ok": false,
            "detail.index": {"gte": 0},
            "detail.in_failed": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.OP_RESULT",
            "detail.ok": false,
            "detail.in_failed": false
          }
        },
        {
          "match": {
            "event": "APP.RUN_SUMMARY",
            "detail.failed_membership_complete": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.RUN_SUMMARY",
            "detail.failed_membership_complete": false
          }
        }
      ]
    },
    {
      "id": "C20",
      "text": "Номер каждой прошедшей операции отсутствует в failed.",
      "check": "test",
      "why_check": "У успешных записей ok=true и in_failed=false; записи с ok=true и in_failed=true запрещены.",
      "expect": [
        {
          "match": {
            "event": "APP.OP_RESULT",
            "detail.ok": true,
            "detail.in_failed": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.OP_RESULT",
            "detail.ok": true,
            "detail.in_failed": true
          }
        }
      ]
    },
    {
      "id": "C21",
      "text": "Итоговый failed совпадает с множеством непрошедших операций, не содержит дублей и расположен по возрастанию.",
      "check": "test",
      "why_check": "Сводка подтверждает точное совпадение списка с результатами операций и выходом, уникальность, неотрицательность и строгое возрастание индексов; любое false-значение запрещено.",
      "expect": [
        {
          "match": {
            "event": "APP.RUN_SUMMARY",
            "detail.failed_list_matches_results": true,
            "detail.failed_list_matches_output": true,
            "detail.failed_indices_unique": true,
            "detail.failed_indices_nonnegative": true,
            "detail.failed_indices_strictly_ascending": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.RUN_SUMMARY",
            "detail.failed_list_matches_results": false
          }
        },
        {
          "none": {
            "event": "APP.RUN_SUMMARY",
            "detail.failed_list_matches_output": false
          }
        },
        {
          "none": {
            "event": "APP.RUN_SUMMARY",
            "detail.failed_indices_unique": false
          }
        },
        {
          "none": {
            "event": "APP.RUN_SUMMARY",
            "detail.failed_indices_nonnegative": false
          }
        },
        {
          "none": {
            "event": "APP.RUN_SUMMARY",
            "detail.failed_indices_strictly_ascending": false
          }
        }
      ]
    }
  ]
}
>>>

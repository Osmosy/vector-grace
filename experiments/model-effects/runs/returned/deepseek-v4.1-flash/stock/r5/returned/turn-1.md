<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 879, "completion_tokens": 9563, "total_tokens": 10442, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 0, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 5962, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00586965, "allowance": 0.00352179, "tokens": {"input": 879, "output": 9563, "reasoning": 5962, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Каждая прошедшая операция in увеличивает свободный остаток ровно на количество операции.",
      "check": "test",
      "why_check": "В записи APP.IN_APPLIED зафиксированы количество и фактическое изменение свободного остатка; ненулевой положительный free_delta и признак равенства изменению количества доказывают увеличение ровно на qty.",
      "expect": [
        {
          "match": {
            "event": "APP.IN_APPLIED",
            "detail.qty": {"gt": 0},
            "detail.free_delta": {"gt": 0},
            "detail.qty_equals_delta": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.IN_APPLIED",
            "detail.free_delta": {"lte": 0}
          }
        },
        {
          "none": {
            "event": "APP.IN_APPLIED",
            "detail.qty_equals_delta": false
          }
        }
      ]
    },
    {
      "id": "C2",
      "text": "Операция in для отсутствовавшего товара создаёт товар, и он остаётся в итоговом stock.",
      "check": "test",
      "why_check": "Запись о создании отсутствовавшего SKU и итоговая запись о наличии всех поступивших SKU показывают, что новый товар создан и не потерян в результате.",
      "expect": [
        {
          "match": {
            "event": "APP.IN_APPLIED",
            "detail.was_missing": true,
            "detail.created_sku": true,
            "detail.free_after": {"gt": 0}
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.IN_APPLIED",
            "detail.was_missing": true,
            "detail.created_sku": false
          }
        },
        {
          "match": {
            "event": "APP.RESULT_EMITTED",
            "detail.all_arrived_skus_present": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.RESULT_EMITTED",
            "detail.all_arrived_skus_present": false
          }
        }
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "Прошедшая операция out списывает только свободный остаток и позволяет довести его до нуля.",
      "check": "test",
      "why_check": "APP.OUT_APPLIED содержит отрицательное изменение только свободного остатка, признак равенства списания количеству операции и запись с free_after = 0; отсутствие отрицательного free_after исключает уход остатка ниже нуля.",
      "expect": [
        {
          "match": {
            "event": "APP.OUT_APPLIED",
            "detail.qty": {"gt": 0},
            "detail.free_delta": {"lt": 0},
            "detail.qty_equals_abs_free_delta": true,
            "detail.reserved_delta": 0,
            "detail.free_after": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.OUT_APPLIED",
            "detail.free_after": {"lt": 0}
          }
        },
        {
          "none": {
            "event": "APP.OUT_APPLIED",
            "detail.reserved_delta": {"ne": 0}
          }
        },
        {
          "none": {
            "event": "APP.OUT_APPLIED",
            "detail.qty_equals_abs_free_delta": false
          }
        }
      ]
    },
    {
      "id": "C4",
      "text": "Операция out при недостатке свободного остатка или отсутствии товара не проходит и ничего не меняет.",
      "check": "test",
      "why_check": "Для обоих запрещённых случаев должны быть записи APP.OUT_REJECTED с причиной и признаком неизменности состояния; отсутствуют прошедшие out с невыполненным предусловием и отклонённые out с изменённым состоянием.",
      "expect": [
        {
          "match": {
            "event": "APP.OUT_REJECTED",
            "detail.reason": "insufficient_free",
            "detail.state_unchanged": true
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.OUT_REJECTED",
            "detail.reason": "unknown_sku",
            "detail.state_unchanged": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.OUT_REJECTED",
            "detail.state_unchanged": false
          }
        },
        {
          "none": {
            "event": "APP.OUT_APPLIED",
            "detail.precondition_ok": false
          }
        },
        {
          "none": {
            "event": "APP.OUT_APPLIED",
            "detail.free_before_lt_qty": true
          }
        }
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C5",
      "text": "Прошедшая операция reserve переносит ровно qty из свободного остатка в резерв и не создаёт отрицательных остатков.",
      "check": "test",
      "why_check": "APP.RESERVE_APPLIED фиксирует отрицательное изменение free, положительное изменение reserved, равенство переносимого количества qty и непротиворечивые остатки после операции.",
      "expect": [
        {
          "match": {
            "event": "APP.RESERVE_APPLIED",
            "detail.qty": {"gt": 0},
            "detail.free_delta": {"lt": 0},
            "detail.reserved_delta": {"gt": 0},
            "detail.qty_moved": true,
            "detail.free_after": {"gte": 0},
            "detail.reserved_after": {"gte": 0}
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.RESERVE_APPLIED",
            "detail.free_delta": {"gte": 0}
          }
        },
        {
          "none": {
            "event": "APP.RESERVE_APPLIED",
            "detail.reserved_delta": {"lte": 0}
          }
        },
        {
          "none": {
            "event": "APP.RESERVE_APPLIED",
            "detail.free_after": {"lt": 0}
          }
        },
        {
          "none": {
            "event": "APP.RESERVE_APPLIED",
            "detail.qty_moved": false
          }
        }
      ]
    },
    {
      "id": "C6",
      "text": "Операция reserve не проходит при недостатке свободного остатка, отсутствии товара или уже действующем таком id и ничего не меняет.",
      "check": "test",
      "why_check": "В логе обязательны отклонения по всем трём причинам с признаком state_unchanged; запрещены успешные reserve при ложном предусловии или уже действующем id.",
      "expect": [
        {
          "match": {
            "event": "APP.RESERVE_REJECTED",
            "detail.reason": "insufficient_free",
            "detail.state_unchanged": true
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.RESERVE_REJECTED",
            "detail.reason": "unknown_sku",
            "detail.state_unchanged": true
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.RESERVE_REJECTED",
            "detail.reason": "duplicate_active_id",
            "detail.state_unchanged": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.RESERVE_REJECTED",
            "detail.state_unchanged": false
          }
        },
        {
          "none": {
            "event": "APP.RESERVE_APPLIED",
            "detail.precondition_ok": false
          }
        },
        {
          "none": {
            "event": "APP.RESERVE_APPLIED",
            "detail.id_was_active_before": true
          }
        }
      ]
    },
    {
      "id": "C7",
      "text": "После отмены резерва тот же id может быть зарезервирован снова, поскольку действующего резерва с ним уже нет.",
      "check": "test",
      "why_check": "Успешный reserve с признаком повторного использования отменённого id показывает, что запрет применяется только к действующему резерву, а не ко всей истории id.",
      "expect": [
        {
          "match": {
            "event": "APP.RESERVE_APPLIED",
            "detail.reused_cancelled_id": true,
            "detail.free_delta": {"lt": 0},
            "detail.reserved_delta": {"gt": 0}
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.RESERVE_REJECTED",
            "detail.reason": "duplicate_active_id",
            "detail.id_was_active": false
          }
        }
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C8",
      "text": "Прошедшая операция cancel возвращает ровно qty из резерва в свободный остаток.",
      "check": "test",
      "why_check": "APP.CANCEL_APPLIED фиксирует положительное изменение free, отрицательное изменение reserved, равенство возвращённого количества qty и неотрицательные остатки; запрещены успешные cancel без активного резерва.",
      "expect": [
        {
          "match": {
            "event": "APP.CANCEL_APPLIED",
            "detail.qty": {"gt": 0},
            "detail.free_delta": {"gt": 0},
            "detail.reserved_delta": {"lt": 0},
            "detail.qty_returned": true,
            "detail.free_after": {"gte": 0},
            "detail.reserved_after": {"gte": 0}
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.CANCEL_APPLIED",
            "detail.free_delta": {"lte": 0}
          }
        },
        {
          "none": {
            "event": "APP.CANCEL_APPLIED",
            "detail.reserved_delta": {"gte": 0}
          }
        },
        {
          "none": {
            "event": "APP.CANCEL_APPLIED",
            "detail.reserved_after": {"lt": 0}
          }
        },
        {
          "none": {
            "event": "APP.CANCEL_APPLIED",
            "detail.qty_returned": false
          }
        },
        {
          "none": {
            "event": "APP.CANCEL_APPLIED",
            "detail.reservation_active_before": false
          }
        }
      ]
    },
    {
      "id": "C9",
      "text": "Операция cancel без действующего резерва не проходит и ничего не меняет.",
      "check": "test",
      "why_check": "Запись APP.CANCEL_REJECTED с причиной no_active_reservation и state_unchanged подтверждает отказ без изменения остатков; записи с признаком изменения состояния запрещены.",
      "expect": [
        {
          "match": {
            "event": "APP.CANCEL_REJECTED",
            "detail.reason": "no_active_reservation",
            "detail.state_unchanged": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.CANCEL_REJECTED",
            "detail.state_unchanged": false
          }
        },
        {
          "none": {
            "event": "APP.CANCEL_APPLIED",
            "detail.precondition_ok": false
          }
        }
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C10",
      "text": "Каждая непрошедшая операция присутствует в failed, а каждая прошедшая отсутствует в нём.",
      "check": "test",
      "why_check": "Для каждой операции пишется APP.OP_RESULT с её индексом, исходом и признаком включения в failed; запрещены несовпадающие комбинации исхода и включения.",
      "expect": [
        {
          "match": {
            "event": "APP.OP_RESULT",
            "detail.index": {"gte": 0},
            "detail.outcome": "failure",
            "detail.listed_in_failed": true
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.OP_RESULT",
            "detail.index": {"gte": 0},
            "detail.outcome": "success",
            "detail.listed_in_failed": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.OP_RESULT",
            "detail.outcome": "failure",
            "detail.listed_in_failed": false
          }
        },
        {
          "none": {
            "event": "APP.OP_RESULT",
            "detail.outcome": "success",
            "detail.listed_in_failed": true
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
      "id": "C11",
      "text": "Номера в failed считаются с нуля, идут по возрастанию, не дублируются и соответствуют всем непрошедшим операциям.",
      "check": "test",
      "why_check": "Итоговая запись APP.RESULT_EMITTED фиксирует нулевую базу индексов, обработку всех операций, упорядоченность и уникальность failed, а также их соответствие исходам операций.",
      "expect": [
        {
          "match": {
            "event": "APP.RESULT_EMITTED",
            "detail.zero_based": true,
            "detail.all_ops_accounted": true,
            "detail.failed_sorted_ascending": true,
            "detail.failed_unique": true,
            "detail.failed_matches_outcomes": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.RESULT_EMITTED",
            "detail.zero_based": false
          }
        },
        {
          "none": {
            "event": "APP.RESULT_EMITTED",
            "detail.all_ops_accounted": false
          }
        },
        {
          "none": {
            "event": "APP.RESULT_EMITTED",
            "detail.failed_sorted_ascending": false
          }
        },
        {
          "none": {
            "event": "APP.RESULT_EMITTED",
            "detail.failed_unique": false
          }
        },
        {
          "none": {
            "event": "APP.RESULT_EMITTED",
            "detail.failed_matches_outcomes": false
          }
        }
      ]
    }
  ]
}
>>>

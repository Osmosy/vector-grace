<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 879, "completion_tokens": 18385, "total_tokens": 19264, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 0, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 14528, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0223257, "allowance": 0.01339542, "tokens": {"input": 879, "output": 18385, "reasoning": 14528, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Успешная операция in для уже известного товара увеличивает свободный остаток на положительную величину и не создаёт товар заново.",
      "check": "test",
      "why_check": "Событие APP.IN.APPLIED содержит признак created и величину изменения свободного остатка free_delta. Наличие положительного free_delta и отсутствие неположительных изменений для существующего товара показывают рост свободного остатка.",
      "expect": [
        {
          "match": {
            "event": "APP.IN.APPLIED",
            "detail.created": false,
            "detail.qty": {"gt": 0},
            "detail.free_delta": {"gt": 0}
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.IN.APPLIED",
            "detail.created": false,
            "detail.free_delta": {"lte": 0}
          }
        }
      ]
    },
    {
      "id": "C2",
      "text": "Операция in может создать отсутствовавший товар: до операции свободный остаток равен нулю, после неё он положителен.",
      "check": "test",
      "why_check": "Событие APP.IN.APPLIED с created=true и free_before=0 фиксирует первоначальное отсутствие товара, а положительные free_delta и free_after — его появление с ненулевым свободным остатком.",
      "expect": [
        {
          "match": {
            "event": "APP.IN.APPLIED",
            "detail.created": true,
            "detail.free_before": 0,
            "detail.free_delta": {"gt": 0},
            "detail.free_after": {"gt": 0}
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.IN.APPLIED",
            "detail.created": true,
            "detail.free_before": {"gt": 0}
          }
        },
        {
          "none": {
            "event": "APP.IN.APPLIED",
            "detail.created": true,
            "detail.free_delta": {"lte": 0}
          }
        }
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "Успешная операция out уменьшает свободный остаток и может списать его полностью до нуля.",
      "check": "test",
      "why_check": "Событие APP.OUT.APPLIED с free_after=0 и отрицательным free_delta фиксирует успешное списание всего свободного остатка. Отсутствие успешных out с неотрицательным free_delta подтверждает уменьшение остатка.",
      "expect": [
        {
          "match": {
            "event": "APP.OUT.APPLIED",
            "detail.qty": {"gt": 0},
            "detail.free_before": {"gt": 0},
            "detail.free_after": 0,
            "detail.free_delta": {"lt": 0}
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.OUT.APPLIED",
            "detail.free_delta": {"gte": 0}
          }
        }
      ]
    },
    {
      "id": "C4",
      "text": "Операция out списывает только свободный остаток и не изменяет резерв.",
      "check": "test",
      "why_check": "Событие APP.OUT.APPLIED фиксирует резерв до и после операции. Нулевой reserved_delta при ненулевом резерве и отрицательном изменении free_delta показывает, что списание идёт только из свободного остатка.",
      "expect": [
        {
          "match": {
            "event": "APP.OUT.APPLIED",
            "detail.reserved_before": {"gt": 0},
            "detail.free_delta": {"lt": 0},
            "detail.reserved_delta": 0
          },
          "min": 1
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
      "text": "При нехватке свободного остатка операция out не проходит даже при наличии резерва и ничего не меняет.",
      "check": "test",
      "why_check": "Событие APP.OUT.REJECTED с причиной insufficient_free, положительным shortfall, сохранённым резервом и нулевыми изменениями остатков фиксирует отказ и отсутствие изменений.",
      "expect": [
        {
          "match": {
            "event": "APP.OUT.REJECTED",
            "detail.reason": "insufficient_free",
            "detail.shortfall": {"gt": 0},
            "detail.reserved_before": {"gt": 0},
            "detail.free_delta": 0,
            "detail.reserved_delta": 0,
            "detail.changed": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.OUT.REJECTED",
            "detail.reason": "insufficient_free",
            "detail.changed": true
          }
        }
      ]
    },
    {
      "id": "C6",
      "text": "Операция out для отсутствующего товара не проходит, не создаёт товар и ничего не меняет.",
      "check": "test",
      "why_check": "Событие APP.OUT.REJECTED с причиной unknown_sku и нулевыми остатками до и после фиксирует отказ. Отсутствие APP.OUT.APPLIED с created=true подтверждает, что out не создаёт товар.",
      "expect": [
        {
          "match": {
            "event": "APP.OUT.REJECTED",
            "detail.reason": "unknown_sku",
            "detail.free_before": 0,
            "detail.free_after": 0,
            "detail.reserved_before": 0,
            "detail.reserved_after": 0,
            "detail.changed": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.OUT.REJECTED",
            "detail.reason": "unknown_sku",
            "detail.changed": true
          }
        },
        {
          "none": {
            "event": "APP.OUT.APPLIED",
            "detail.created": true
          }
        }
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C7",
      "text": "Успешная операция reserve переносит количество из свободного остатка в резерв и делает резерв с указанным id действующим.",
      "check": "test",
      "why_check": "Событие APP.RESERVE.APPLIED содержит отрицательный free_delta, положительный reserved_delta, признак равенства переносимого количества qty и active_after=true. Это показывает переход свободного остатка в активный резерв.",
      "expect": [
        {
          "match": {
            "event": "APP.RESERVE.APPLIED",
            "detail.reserve_id": {"exists": true},
            "detail.qty": {"gt": 0},
            "detail.free_delta": {"lt": 0},
            "detail.reserved_delta": {"gt": 0},
            "detail.transfer_matches_qty": true,
            "detail.active_after": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.RESERVE.APPLIED",
            "detail.transfer_matches_qty": false
          }
        },
        {
          "none": {
            "event": "APP.RESERVE.APPLIED",
            "detail.active_after": false
          }
        }
      ]
    },
    {
      "id": "C8",
      "text": "При нехватке свободного остатка reserve не проходит и не меняет остатки.",
      "check": "test",
      "why_check": "Событие APP.RESERVE.REJECTED с причиной insufficient_free, положительным shortfall и нулевыми изменениями свободного и зарезервированного остатков фиксирует отказ без побочного эффекта.",
      "expect": [
        {
          "match": {
            "event": "APP.RESERVE.REJECTED",
            "detail.reason": "insufficient_free",
            "detail.shortfall": {"gt": 0},
            "detail.free_delta": 0,
            "detail.reserved_delta": 0,
            "detail.changed": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.RESERVE.REJECTED",
            "detail.reason": "insufficient_free",
            "detail.changed": true
          }
        }
      ]
    },
    {
      "id": "C9",
      "text": "Reserve для отсутствующего товара не проходит и ничего не меняет.",
      "check": "test",
      "why_check": "Событие APP.RESERVE.REJECTED с причиной unknown_sku и нулевыми изменениями остатков фиксирует отказ для отсутствующего товара.",
      "expect": [
        {
          "match": {
            "event": "APP.RESERVE.REJECTED",
            "detail.reason": "unknown_sku",
            "detail.free_delta": 0,
            "detail.reserved_delta": 0,
            "detail.changed": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.RESERVE.REJECTED",
            "detail.reason": "unknown_sku",
            "detail.changed": true
          }
        }
      ]
    },
    {
      "id": "C10",
      "text": "Reserve с уже действующим id не проходит и ничего не меняет.",
      "check": "test",
      "why_check": "Событие APP.RESERVE.REJECTED с причиной duplicate_active_id и active_before=true фиксирует обнаружение действующего резерва. Нулевые изменения и отсутствие успешного reserve с active_before=true подтверждают отказ.",
      "expect": [
        {
          "match": {
            "event": "APP.RESERVE.REJECTED",
            "detail.reason": "duplicate_active_id",
            "detail.active_before": true,
            "detail.free_delta": 0,
            "detail.reserved_delta": 0,
            "detail.changed": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.RESERVE.REJECTED",
            "detail.reason": "duplicate_active_id",
            "detail.changed": true
          }
        },
        {
          "none": {
            "event": "APP.RESERVE.APPLIED",
            "detail.active_before": true
          }
        }
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C11",
      "text": "Успешная операция cancel возвращает весь резерв с указанным id в свободный остаток и завершает этот резерв.",
      "check": "test",
      "why_check": "Событие APP.CANCEL.APPLIED содержит положительный free_delta, отрицательный reserved_delta, признак равенства возвращаемого количества qty и active_after=false. Это показывает возврат резерва и снятие его активности.",
      "expect": [
        {
          "match": {
            "event": "APP.CANCEL.APPLIED",
            "detail.reserve_id": {"exists": true},
            "detail.qty": {"gt": 0},
            "detail.free_delta": {"gt": 0},
            "detail.reserved_delta": {"lt": 0},
            "detail.return_matches_qty": true,
            "detail.active_after": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.CANCEL.APPLIED",
            "detail.return_matches_qty": false
          }
        },
        {
          "none": {
            "event": "APP.CANCEL.APPLIED",
            "detail.active_after": true
          }
        }
      ]
    },
    {
      "id": "C12",
      "text": "Cancel при отсутствии действующего резерва с таким id не проходит и ничего не меняет.",
      "check": "test",
      "why_check": "Событие APP.CANCEL.REJECTED с причиной no_active_reservation, active_found=false и нулевыми изменениями обоих остатков фиксирует отказ без побочного эффекта.",
      "expect": [
        {
          "match": {
            "event": "APP.CANCEL.REJECTED",
            "detail.reason": "no_active_reservation",
            "detail.active_found": false,
            "detail.free_delta": 0,
            "detail.reserved_delta": 0,
            "detail.changed": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.CANCEL.REJECTED",
            "detail.reason": "no_active_reservation",
            "detail.changed": true
          }
        }
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C13",
      "text": "Номер каждой непрошедшей операции попадает в failed.",
      "check": "test",
      "why_check": "Событие APP.OP.RESULT для каждой операции содержит ok и listed_in_failed. Наличие записей ok=false, listed_in_failed=true и отсутствие записей ok=false, listed_in_failed=false показывают включение всех неуспешных номеров в failed.",
      "expect": [
        {
          "match": {
            "event": "APP.OP.RESULT",
            "detail.index": {"gte": 0},
            "detail.ok": false,
            "detail.listed_in_failed": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.OP.RESULT",
            "detail.ok": false,
            "detail.listed_in_failed": false
          }
        }
      ]
    },
    {
      "id": "C14",
      "text": "Номер каждой прошедшей операции отсутствует в failed.",
      "check": "test",
      "why_check": "В событии APP.OP.RESULT прошедшая операция имеет ok=true и listed_in_failed=false. Отсутствие записей ok=true, listed_in_failed=true исключает попадание успешных номеров в failed.",
      "expect": [
        {
          "match": {
            "event": "APP.OP.RESULT",
            "detail.index": {"gte": 0},
            "detail.ok": true,
            "detail.listed_in_failed": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.OP.RESULT",
            "detail.ok": true,
            "detail.listed_in_failed": true
          }
        }
      ]
    },
    {
      "id": "C15",
      "text": "Итоговый список failed соответствует результатам операций, не содержит повторов и отсортирован по возрастанию номеров.",
      "check": "test",
      "why_check": "Событие APP.RUN.RESULT содержит сериализованный фактический список failed и вычисленные признаки соответствия результатам операций, уникальности и строгого возрастания. Наличие истинных признаков и отсутствие ложных доказывает требуемый вид итогового списка.",
      "expect": [
        {
          "match": {
            "event": "APP.RUN.RESULT",
            "detail.failed_serialized": {"exists": true},
            "detail.failed_count": {"gte": 0},
            "detail.failed_matches_results": true,
            "detail.failed_unique": true,
            "detail.failed_strictly_ascending": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.RUN.RESULT",
            "detail.failed_matches_results": false
          }
        },
        {
          "none": {
            "event": "APP.RUN.RESULT",
            "detail.failed_unique": false
          }
        },
        {
          "none": {
            "event": "APP.RUN.RESULT",
            "detail.failed_strictly_ascending": false
          }
        }
      ]
    }
  ]
}
>>>

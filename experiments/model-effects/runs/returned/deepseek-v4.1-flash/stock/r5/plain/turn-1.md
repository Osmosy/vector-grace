<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 879, "completion_tokens": 14234, "total_tokens": 15113, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 0, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 9781, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00867225, "allowance": 0.00520335, "tokens": {"input": 879, "output": 14234, "reasoning": 9781, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Успешная операция in увеличивает свободный остаток на величину qty и не изменяет резерв.",
      "check": "test",
      "why_check": "В логе фиксируются фактические дельты остатков и результат проверки бухгалтерского равенства; положительная дельта free при нулевой дельте reserved доказывает требуемое изменение.",
      "expect": [
        {
          "match": {
            "event": "APP.IN.APPLIED",
            "detail.qty": {"gt": 0},
            "detail.free_delta": {"gt": 0},
            "detail.reserved_delta": 0,
            "detail.accounting_ok": true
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
            "detail.reserved_delta": {"ne": 0}
          }
        },
        {
          "none": {
            "event": "APP.IN.APPLIED",
            "detail.accounting_ok": false
          }
        },
        {
          "none": {
            "event": "APP.IN.APPLIED",
            "detail.accounting_ok": {"exists": false}
          }
        }
      ]
    },
    {
      "id": "C2",
      "text": "Операция in может создать отсутствовавший товар, и созданный товар присутствует в итоговом остатке.",
      "check": "test",
      "why_check": "Событие создания SKU и запись итогового остатка с признаком присутствия доказывают поддержку ранее отсутствовавшего товара.",
      "expect": [
        {
          "match": {
            "event": "APP.IN.APPLIED",
            "detail.sku_created": true,
            "detail.accounting_ok": true
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.SKU.CREATED",
            "detail.sku": {"exists": true}
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.FINAL.STOCK",
            "detail.present": true,
            "detail.free": {"gte": 0},
            "detail.reserved": {"gte": 0}
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.FINAL.STOCK",
            "detail.present": false
          }
        }
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C1",
      "text": "Успешная операция out списывает только свободный остаток и никогда не допускает отрицательного свободного остатка.",
      "check": "test",
      "why_check": "Отрицательная дельта free, нулевая дельта reserved и проверка неотрицательности после операции показывают источник и допустимость списания.",
      "expect": [
        {
          "match": {
            "event": "APP.OUT.APPLIED",
            "detail.debit_source": "FREE",
            "detail.qty": {"gt": 0},
            "detail.free_delta": {"lt": 0},
            "detail.reserved_delta": 0,
            "detail.free_after": {"gte": 0},
            "detail.accounting_ok": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.OUT.APPLIED",
            "detail.debit_source": {"ne": "FREE"}
          }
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
            "detail.reserved_delta": {"ne": 0}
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
            "detail.accounting_ok": false
          }
        }
      ]
    },
    {
      "id": "C2",
      "text": "Свободный остаток можно списать полностью до нуля.",
      "check": "test",
      "why_check": "Успешное out с положительным остатком до операции и нулевым после неё доказывает допустимость границы нуля.",
      "expect": [
        {
          "match": {
            "event": "APP.OUT.APPLIED",
            "detail.free_before": {"gt": 0},
            "detail.free_after": 0,
            "detail.qty": {"gt": 0}
          },
          "min": 1
        }
      ]
    },
    {
      "id": "C3",
      "text": "out при нехватке свободного остатка не проходит и ничего не меняет.",
      "check": "test",
      "why_check": "Запись отказа с причиной INSUFFICIENT_FREE и нулевыми дельтами показывает, что операция отклонена без изменения склада.",
      "expect": [
        {
          "match": {
            "event": "APP.OUT.REJECTED",
            "detail.reason": "INSUFFICIENT_FREE",
            "detail.changed": false,
            "detail.free_delta": 0,
            "detail.reserved_delta": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.OUT.REJECTED",
            "detail.reason": "INSUFFICIENT_FREE",
            "detail.changed": true
          }
        },
        {
          "none": {
            "event": "APP.OUT.REJECTED",
            "detail.reason": "INSUFFICIENT_FREE",
            "detail.free_delta": {"ne": 0}
          }
        },
        {
          "none": {
            "event": "APP.OUT.REJECTED",
            "detail.reason": "INSUFFICIENT_FREE",
            "detail.reserved_delta": {"ne": 0}
          }
        }
      ]
    },
    {
      "id": "C4",
      "text": "out отсутствующего товара не проходит и ничего не меняет.",
      "check": "test",
      "why_check": "Отказ MISSING_SKU с признаком отсутствия товара и нулевыми дельтами доказывает обработку отсутствующего SKU.",
      "expect": [
        {
          "match": {
            "event": "APP.OUT.REJECTED",
            "detail.reason": "MISSING_SKU",
            "detail.sku_existed": false,
            "detail.changed": false,
            "detail.free_delta": 0,
            "detail.reserved_delta": 0
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.OUT.APPLIED",
            "detail.sku_existed": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.OUT.APPLIED",
            "detail.sku_existed": false
          }
        }
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C1",
      "text": "Успешный reserve переносит qty из свободного остатка в резерв и не допускает отрицательного свободного остатка.",
      "check": "test",
      "why_check": "Отрицательная дельта free, положительная дельта reserved, неотрицательный free_after и признак сохранения баланса показывают корректный перенос.",
      "expect": [
        {
          "match": {
            "event": "APP.RESERVE.APPLIED",
            "detail.qty": {"gt": 0},
            "detail.free_delta": {"lt": 0},
            "detail.reserved_delta": {"gt": 0},
            "detail.free_after": {"gte": 0},
            "detail.reservation_active": true,
            "detail.accounting_ok": true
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
        },
        {
          "none": {
            "event": "APP.RESERVE.APPLIED",
            "detail.accounting_ok": false
          }
        }
      ]
    },
    {
      "id": "C2",
      "text": "reserve при нехватке свободного остатка не проходит и не меняет остатки.",
      "check": "test",
      "why_check": "Отказ INSUFFICIENT_FREE с нулевыми дельтами подтверждает отклонение без побочных эффектов.",
      "expect": [
        {
          "match": {
            "event": "APP.RESERVE.REJECTED",
            "detail.reason": "INSUFFICIENT_FREE",
            "detail.changed": false,
            "detail.free_delta": 0,
            "detail.reserved_delta": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.RESERVE.REJECTED",
            "detail.reason": "INSUFFICIENT_FREE",
            "detail.changed": true
          }
        }
      ]
    },
    {
      "id": "C3",
      "text": "reserve отсутствующего товара не проходит и не меняет остатки.",
      "check": "test",
      "why_check": "Отказ MISSING_SKU с нулевыми дельтами подтверждает обработку отсутствующего SKU.",
      "expect": [
        {
          "match": {
            "event": "APP.RESERVE.REJECTED",
            "detail.reason": "MISSING_SKU",
            "detail.changed": false,
            "detail.free_delta": 0,
            "detail.reserved_delta": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.RESERVE.REJECTED",
            "detail.reason": "MISSING_SKU",
            "detail.changed": true
          }
        }
      ]
    },
    {
      "id": "C4",
      "text": "reserve с уже действующим id не проходит, не создаёт дубликат и не меняет остатки.",
      "check": "test",
      "why_check": "Отказ DUPLICATE_ACTIVE_ID с признаком существующего активного резерва и нулевыми дельтами доказывает запрет дубликата.",
      "expect": [
        {
          "match": {
            "event": "APP.RESERVE.REJECTED",
            "detail.reason": "DUPLICATE_ACTIVE_ID",
            "detail.existing_reservation_active": true,
            "detail.changed": false,
            "detail.free_delta": 0,
            "detail.reserved_delta": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.RESERVE.APPLIED",
            "detail.existing_reservation_active": true
          }
        },
        {
          "none": {
            "event": "APP.RESERVE.REJECTED",
            "detail.reason": "DUPLICATE_ACTIVE_ID",
            "detail.changed": true
          }
        }
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C1",
      "text": "Успешный cancel возвращает qty из резерва в свободный остаток и снимает активность резерва.",
      "check": "test",
      "why_check": "Положительная дельта free, отрицательная дельта reserved, переход active_before=true к active_after=false и проверка баланса доказывают возврат и удаление резерва.",
      "expect": [
        {
          "match": {
            "event": "APP.CANCEL.APPLIED",
            "detail.qty": {"gt": 0},
            "detail.free_delta": {"gt": 0},
            "detail.reserved_delta": {"lt": 0},
            "detail.active_before": true,
            "detail.active_after": false,
            "detail.accounting_ok": true
          },
          "min": 1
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
        },
        {
          "none": {
            "event": "APP.CANCEL.APPLIED",
            "detail.active_before": false
          }
        },
        {
          "none": {
            "event": "APP.CANCEL.APPLIED",
            "detail.active_after": true
          }
        },
        {
          "none": {
            "event": "APP.CANCEL.APPLIED",
            "detail.accounting_ok": false
          }
        }
      ]
    },
    {
      "id": "C2",
      "text": "cancel без действующего резерва с указанным id не проходит и ничего не меняет.",
      "check": "test",
      "why_check": "Отказ NO_ACTIVE_RESERVATION с active=false и нулевыми дельтами доказывает невозможность отмены несуществующего или уже отменённого резерва.",
      "expect": [
        {
          "match": {
            "event": "APP.CANCEL.REJECTED",
            "detail.reason": "NO_ACTIVE_RESERVATION",
            "detail.reservation_active": false,
            "detail.changed": false,
            "detail.free_delta": 0,
            "detail.reserved_delta": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.CANCEL.REJECTED",
            "detail.reason": "NO_ACTIVE_RESERVATION",
            "detail.changed": true
          }
        },
        {
          "none": {
            "event": "APP.CANCEL.APPLIED",
            "detail.active_before": false
          }
        }
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C1",
      "text": "Операции нумеруются с нуля.",
      "check": "test",
      "why_check": "Наличие записи операции с индексом 0 и отсутствие отрицательных или пропущенных индексов подтверждает нумерацию с нуля.",
      "expect": [
        {
          "match": {
            "event": "APP.OP.RECORDED",
            "detail.index": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.OP.RECORDED",
            "detail.index": {"lt": 0}
          }
        },
        {
          "none": {
            "event": "APP.OP.RECORDED",
            "detail.index": {"exists": false}
          }
        }
      ]
    },
    {
      "id": "C2",
      "text": "Номер каждой непрошедшей операции присутствует в failed.",
      "check": "test",
      "why_check": "Для каждого отказа фиксируется membership-признак относительно итогового списка failed, а каждый элемент failed имеет признак непрошедшей операции.",
      "expect": [
        {
          "match": {
            "event": "APP.OP.FAILED",
            "detail.index": {"gte": 0},
            "detail.listed_in_failed": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.OP.FAILED",
            "detail.listed_in_failed": false
          }
        },
        {
          "none": {
            "event": "APP.OP.FAILED",
            "detail.listed_in_failed": {"exists": false}
          }
        },
        {
          "match": {
            "event": "APP.FAILED.INDEX",
            "detail.index": {"gte": 0},
            "detail.operation_passed": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.FAILED.INDEX",
            "detail.operation_passed": true
          }
        },
        {
          "none": {
            "event": "APP.FAILED.INDEX",
            "detail.operation_passed": {"exists": false}
          }
        }
      ]
    },
    {
      "id": "C3",
      "text": "Номера прошедших операций отсутствуют в failed.",
      "check": "test",
      "why_check": "Для каждой успешной операции фиксируется отсутствие в failed; никакой элемент failed не может относиться к прошедшей операции.",
      "expect": [
        {
          "match": {
            "event": "APP.OP.PASSED",
            "detail.index": {"gte": 0},
            "detail.listed_in_failed": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.OP.PASSED",
            "detail.listed_in_failed": true
          }
        },
        {
          "none": {
            "event": "APP.OP.PASSED",
            "detail.listed_in_failed": {"exists": false}
          }
        },
        {
          "none": {
            "event": "APP.FAILED.INDEX",
            "detail.operation_passed": true
          }
        }
      ]
    },
    {
      "id": "C4",
      "text": "Итоговый failed отсортирован по возрастанию и не содержит дубликатов.",
      "check": "test",
      "why_check": "Сводная запись фиксирует проверку порядка и уникальности итогового списка failed.",
      "expect": [
        {
          "match": {
            "event": "APP.RESULT.SUMMARY",
            "detail.failed_order": "ASCENDING",
            "detail.failed_unique": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.RESULT.SUMMARY",
            "detail.failed_order": {"ne": "ASCENDING"}
          }
        },
        {
          "none": {
            "event": "APP.RESULT.SUMMARY",
            "detail.failed_unique": false
          }
        },
        {
          "none": {
            "event": "APP.FAILED.INDEX",
            "detail.out_of_order": true
          }
        }
      ]
    }
  ]
}
>>>

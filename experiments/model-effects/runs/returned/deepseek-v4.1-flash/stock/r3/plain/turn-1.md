<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 879, "completion_tokens": 13886, "total_tokens": 14765, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 9389}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00846345, "allowance": 0.00507807, "tokens": {"input": 879, "output": 13886, "reasoning": 9389, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "REQ-0001-C1",
      "text": "Успешная операция in увеличивает свободный остаток ровно на количество операции, а не на другое значение.",
      "check": "test",
      "why_check": "Событие APP.IN содержит фактическую дельту свободного остатка и результат её сравнения с qty; запрещающие условия исключают нулевую, отрицательную или неверную дельту.",
      "expect": [
        {
          "match": {
            "event": "APP.IN",
            "detail.status": "applied",
            "detail.free_delta": {"gt": 0},
            "detail.delta_eq_qty": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.IN",
            "detail.status": "applied",
            "detail.free_delta": {"lte": 0}
          }
        },
        {
          "none": {
            "event": "APP.IN",
            "detail.status": "applied",
            "detail.delta_eq_qty": false
          }
        },
        {
          "none": {
            "event": "APP.IN",
            "detail.status": "rejected"
          }
        }
      ]
    },
    {
      "id": "REQ-0001-C2",
      "text": "Операция in может создать товар, которого не было в начальном остатке.",
      "check": "test",
      "why_check": "В логе должна быть успешная операция in с признаками отсутствия товара до операции и его создания после неё; противоречащие записи запрещены.",
      "expect": [
        {
          "match": {
            "event": "APP.IN",
            "detail.status": "applied",
            "detail.sku_was_absent": true,
            "detail.created_sku": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.IN",
            "detail.status": "applied",
            "detail.sku_was_absent": true,
            "detail.created_sku": false
          }
        }
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "REQ-0002-C1",
      "text": "Успешная операция out списывает количество только из свободного остатка, уменьшая его ровно на qty и не изменяя резерв.",
      "check": "test",
      "why_check": "Событие APP.OUT для применённой операции фиксирует источник free, отрицательную дельту свободного остатка, нулевую дельту резерва и точное совпадение дельты с qty; запрещающие условия исключают списание из резерва и неверную величину.",
      "expect": [
        {
          "match": {
            "event": "APP.OUT",
            "detail.status": "applied",
            "detail.source": "free",
            "detail.free_delta": {"lt": 0},
            "detail.reserved_delta": 0,
            "detail.delta_eq_qty": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.OUT",
            "detail.status": "applied",
            "detail.source": {"ne": "free"}
          }
        },
        {
          "none": {
            "event": "APP.OUT",
            "detail.status": "applied",
            "detail.free_delta": {"gte": 0}
          }
        },
        {
          "none": {
            "event": "APP.OUT",
            "detail.status": "applied",
            "detail.reserved_delta": {"ne": 0}
          }
        },
        {
          "none": {
            "event": "APP.OUT",
            "detail.status": "applied",
            "detail.delta_eq_qty": false
          }
        },
        {
          "none": {
            "event": "APP.OUT",
            "detail.status": "applied",
            "detail.free_after": {"lt": 0}
          }
        }
      ]
    },
    {
      "id": "REQ-0002-C2",
      "text": "Свободный остаток разрешено списать полностью до нуля.",
      "check": "test",
      "why_check": "В логе должна присутствовать применённая операция out, после которой свободный остаток равен нулю, и не должно быть успешного списания в отрицательный остаток.",
      "expect": [
        {
          "match": {
            "event": "APP.OUT",
            "detail.status": "applied",
            "detail.free_after": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.OUT",
            "detail.status": "applied",
            "detail.free_after": {"lt": 0}
          }
        }
      ]
    },
    {
      "id": "REQ-0002-C3",
      "text": "При нехватке свободного остатка операция out отклоняется и не изменяет остатки.",
      "check": "test",
      "why_check": "В логе должно быть отклонение с причиной insufficient_free и подтверждением неизменности состояния; записи об изменении остатка при таком отказе запрещены.",
      "expect": [
        {
          "match": {
            "event": "APP.OUT",
            "detail.status": "rejected",
            "detail.reason": "insufficient_free",
            "detail.state_unchanged": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.OUT",
            "detail.status": "rejected",
            "detail.state_unchanged": false
          }
        },
        {
          "none": {
            "event": "APP.OUT",
            "detail.status": "rejected",
            "detail.free_delta": {"ne": 0}
          }
        },
        {
          "none": {
            "event": "APP.OUT",
            "detail.status": "rejected",
            "detail.reserved_delta": {"ne": 0}
          }
        }
      ]
    },
    {
      "id": "REQ-0002-C4",
      "text": "При отсутствии товара операция out отклоняется без изменения состояния.",
      "check": "test",
      "why_check": "В логе должно быть отклонение out для неизвестного товара с признаком неизменности состояния, а не создание отрицательного или нулевого остатка.",
      "expect": [
        {
          "match": {
            "event": "APP.OUT",
            "detail.status": "rejected",
            "detail.reason": "unknown_sku",
            "detail.state_unchanged": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.OUT",
            "detail.status": "rejected",
            "detail.reason": "unknown_sku",
            "detail.state_unchanged": false
          }
        }
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "REQ-0003-C1",
      "text": "Успешный reserve переносит ровно qty из свободного остатка в резерв и становится действующим резервом с указанным id.",
      "check": "test",
      "why_check": "Событие APP.RESERVE фиксирует отрицательную дельту free, положительную дельту reserved, равенство перенесённой величины qty и активность резерва; запрещающие условия исключают неверное или частичное резервирование.",
      "expect": [
        {
          "match": {
            "event": "APP.RESERVE",
            "detail.status": "applied",
            "detail.free_delta": {"lt": 0},
            "detail.reserved_delta": {"gt": 0},
            "detail.transfer_eq_qty": true,
            "detail.active": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.RESERVE",
            "detail.status": "applied",
            "detail.free_delta": {"gte": 0}
          }
        },
        {
          "none": {
            "event": "APP.RESERVE",
            "detail.status": "applied",
            "detail.reserved_delta": {"lte": 0}
          }
        },
        {
          "none": {
            "event": "APP.RESERVE",
            "detail.status": "applied",
            "detail.transfer_eq_qty": false
          }
        },
        {
          "none": {
            "event": "APP.RESERVE",
            "detail.status": "applied",
            "detail.active": false
          }
        },
        {
          "none": {
            "event": "APP.RESERVE",
            "detail.status": "applied",
            "detail.free_after": {"lt": 0}
          }
        }
      ]
    },
    {
      "id": "REQ-0003-C2",
      "text": "reserve при нехватке свободного остатка отклоняется и ничего не меняет.",
      "check": "test",
      "why_check": "В логе должно быть отклонение reserve с причиной insufficient_free и state_unchanged=true; запрещается ненулевое изменение free или reserved при таком отказе.",
      "expect": [
        {
          "match": {
            "event": "APP.RESERVE",
            "detail.status": "rejected",
            "detail.reason": "insufficient_free",
            "detail.state_unchanged": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.RESERVE",
            "detail.status": "rejected",
            "detail.state_unchanged": false
          }
        },
        {
          "none": {
            "event": "APP.RESERVE",
            "detail.status": "rejected",
            "detail.free_delta": {"ne": 0}
          }
        },
        {
          "none": {
            "event": "APP.RESERVE",
            "detail.status": "rejected",
            "detail.reserved_delta": {"ne": 0}
          }
        }
      ]
    },
    {
      "id": "REQ-0003-C3",
      "text": "reserve для отсутствующего товара отклоняется без изменения состояния.",
      "check": "test",
      "why_check": "В логе должно быть отклонение reserve с причиной unknown_sku и признаком неизменности состояния.",
      "expect": [
        {
          "match": {
            "event": "APP.RESERVE",
            "detail.status": "rejected",
            "detail.reason": "unknown_sku",
            "detail.state_unchanged": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.RESERVE",
            "detail.status": "rejected",
            "detail.reason": "unknown_sku",
            "detail.state_unchanged": false
          }
        }
      ]
    },
    {
      "id": "REQ-0003-C4",
      "text": "reserve с уже действующим id отклоняется и не создаёт второй активный резерв.",
      "check": "test",
      "why_check": "В логе должно быть отклонение duplicate_active_id при id_was_active=true и неизменном состоянии; успешный reserve с уже активным id запрещён.",
      "expect": [
        {
          "match": {
            "event": "APP.RESERVE",
            "detail.status": "rejected",
            "detail.reason": "duplicate_active_id",
            "detail.id_was_active": true,
            "detail.state_unchanged": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.RESERVE",
            "detail.status": "applied",
            "detail.id_was_active": true
          }
        },
        {
          "none": {
            "event": "APP.RESERVE",
            "detail.status": "rejected",
            "detail.reason": "duplicate_active_id",
            "detail.state_unchanged": false
          }
        }
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "REQ-0004-C1",
      "text": "Успешный cancel возвращает в свободный остаток ровно зарезервированное количество и деактивирует резерв.",
      "check": "test",
      "why_check": "Событие APP.CANCEL фиксирует положительную дельту free, отрицательную дельту reserved, точное соответствие возврата величине резерва, активный резерв до отмены и его деактивацию после; запрещающие условия исключают частичный или повторный возврат.",
      "expect": [
        {
          "match": {
            "event": "APP.CANCEL",
            "detail.status": "applied",
            "detail.id_was_active": true,
            "detail.free_delta": {"gt": 0},
            "detail.reserved_delta": {"lt": 0},
            "detail.returned_eq_reserved": true,
            "detail.deactivated": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.CANCEL",
            "detail.status": "applied",
            "detail.id_was_active": false
          }
        },
        {
          "none": {
            "event": "APP.CANCEL",
            "detail.status": "applied",
            "detail.free_delta": {"lte": 0}
          }
        },
        {
          "none": {
            "event": "APP.CANCEL",
            "detail.status": "applied",
            "detail.reserved_delta": {"gte": 0}
          }
        },
        {
          "none": {
            "event": "APP.CANCEL",
            "detail.status": "applied",
            "detail.returned_eq_reserved": false
          }
        },
        {
          "none": {
            "event": "APP.CANCEL",
            "detail.status": "applied",
            "detail.deactivated": false
          }
        },
        {
          "none": {
            "event": "APP.CANCEL",
            "detail.status": "applied",
            "detail.reserved_after": {"lt": 0}
          }
        }
      ]
    },
    {
      "id": "REQ-0004-C2",
      "text": "cancel без действующего резерва с указанным id отклоняется и не меняет остатки.",
      "check": "test",
      "why_check": "В логе должно быть отклонение reservation_not_found при id_was_active=false и state_unchanged=true; запрещаются изменения остатков и успешная отмена неактивного резерва.",
      "expect": [
        {
          "match": {
            "event": "APP.CANCEL",
            "detail.status": "rejected",
            "detail.reason": "reservation_not_found",
            "detail.id_was_active": false,
            "detail.state_unchanged": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.CANCEL",
            "detail.status": "rejected",
            "detail.state_unchanged": false
          }
        },
        {
          "none": {
            "event": "APP.CANCEL",
            "detail.status": "rejected",
            "detail.free_delta": {"ne": 0}
          }
        },
        {
          "none": {
            "event": "APP.CANCEL",
            "detail.status": "rejected",
            "detail.reserved_delta": {"ne": 0}
          }
        },
        {
          "none": {
            "event": "APP.CANCEL",
            "detail.status": "applied",
            "detail.id_was_active": false
          }
        }
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "REQ-0005-C1",
      "text": "Каждая непрошедшая операция присутствует в failed, а каждая прошедшая отсутствует в failed.",
      "check": "test",
      "why_check": "Для каждой операции лог содержит APP.OP с фактическим ok и фактическим членством её индекса в возвращённом failed; запрещающие условия исключают несоответствие в обе стороны, а APP.RUN подтверждает, что учтены все операции.",
      "expect": [
        {
          "match": {
            "event": "APP.OP",
            "detail.ok": false,
            "detail.in_failed": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.OP",
            "detail.ok": false,
            "detail.in_failed": false
          }
        },
        {
          "none": {
            "event": "APP.OP",
            "detail.ok": true,
            "detail.in_failed": true
          }
        },
        {
          "match": {
            "event": "APP.RUN",
            "detail.all_ops_accounted": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.RUN",
            "detail.all_ops_accounted": false
          }
        }
      ]
    },
    {
      "id": "REQ-0005-C2",
      "text": "Номера в failed идут строго по возрастанию и не дублируются.",
      "check": "test",
      "why_check": "Итоговая запись APP.RUN содержит проверку фактического списка failed на строгое возрастание и уникальность; противоречащие записи запрещены.",
      "expect": [
        {
          "match": {
            "event": "APP.RUN",
            "detail.failed_indices_strictly_increasing": true,
            "detail.failed_unique": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.RUN",
            "detail.failed_indices_strictly_increasing": false
          }
        },
        {
          "none": {
            "event": "APP.RUN",
            "detail.failed_unique": false
          }
        }
      ]
    },
    {
      "id": "REQ-0005-C3",
      "text": "Номера операций отсчитываются с нуля, а failed содержит только индексы реально отклонённых операций.",
      "check": "test",
      "why_check": "В логе фиксируется нулевая база индексации, наличие операции с индексом 0 и отсутствие отрицательных индексов; APP.RUN подтверждает, что список failed состоит только из отклонённых операций.",
      "expect": [
        {
          "match": {
            "event": "APP.RUN",
            "detail.index_base": 0,
            "detail.failed_has_only_rejected_ops": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.RUN",
            "detail.index_base": {"ne": 0}
          }
        },
        {
          "none": {
            "event": "APP.RUN",
            "detail.failed_has_only_rejected_ops": false
          }
        },
        {
          "match": {
            "event": "APP.OP",
            "detail.index": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.OP",
            "detail.index": {"lt": 0}
          }
        }
      ]
    }
  ]
}
>>>

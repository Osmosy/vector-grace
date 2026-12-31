<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 879, "completion_tokens": 15123, "total_tokens": 16002, "prompt_cache_hit_tokens": 0, "prompt_cache_miss_tokens": 879, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 10757}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0184113, "allowance": 0.01104678, "tokens": {"input": 879, "output": 15123, "reasoning": 10757, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Успешная операция in увеличивает свободный остаток на qty и не изменяет резерв.",
      "check": "test",
      "why_check": "В логе фиксируется фактический эффект операции: формула free_after=free_before+qty, положительная дельта свободного остатка и отсутствие изменения резерва. Запрет обратных эффектов исключает увеличение не на ту величину или затронутый резерв.",
      "expect": [
        {
          "match": {
            "event": "APP.APPLIED",
            "detail.op": "in",
            "detail.effect": "free_plus_qty",
            "detail.reserved_changed": false,
            "detail.free_after_nonnegative": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.APPLIED",
            "detail.op": "in",
            "detail.effect": {"ne": "free_plus_qty"}
          }
        },
        {
          "none": {
            "event": "APP.APPLIED",
            "detail.op": "in",
            "detail.reserved_changed": true
          }
        },
        {
          "none": {
            "event": "APP.APPLIED",
            "detail.op": "in",
            "detail.free_delta": {"lte": 0}
          }
        }
      ]
    },
    {
      "id": "C2",
      "text": "Операция in может создать ранее отсутствовавший товар с нулевым резервом.",
      "check": "test",
      "why_check": "Запись о применении in с stock_created=true и reserved_after=0 доказывает создание нового SKU. Отсутствие отказа по причине missing_stock у in подтверждает, что отсутствие товара не является ошибкой для пополнения.",
      "expect": [
        {
          "match": {
            "event": "APP.APPLIED",
            "detail.op": "in",
            "detail.stock_created": true,
            "detail.effect": "free_plus_qty",
            "detail.reserved_after": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.REJECTED",
            "detail.op": "in",
            "detail.reason": "missing_stock"
          }
        }
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "Успешная операция out списывает количество только из свободного остатка и не допускает отрицательного свободного остатка.",
      "check": "test",
      "why_check": "Эффект free_minus_qty, отрицательная дельта free, неизменный резерв и free_after>=0 показывают, что списание идёт именно из свободного остатка. Запрет отрицательного free_after и неверного эффекта исключает списание в минус или из резерва.",
      "expect": [
        {
          "match": {
            "event": "APP.APPLIED",
            "detail.op": "out",
            "detail.effect": "free_minus_qty",
            "detail.reserved_changed": false,
            "detail.free_after": {"gte": 0}
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.APPLIED",
            "detail.op": "out",
            "detail.effect": {"ne": "free_minus_qty"}
          }
        },
        {
          "none": {
            "event": "APP.APPLIED",
            "detail.op": "out",
            "detail.reserved_changed": true
          }
        },
        {
          "none": {
            "event": "APP.APPLIED",
            "detail.op": "out",
            "detail.free_after": {"lt": 0}
          }
        },
        {
          "none": {
            "event": "APP.APPLIED",
            "detail.op": "out",
            "detail.free_delta": {"gte": 0}
          }
        }
      ]
    },
    {
      "id": "C4",
      "text": "Операцию out можно выполнить на всё доступное свободное количество, доведя остаток до нуля.",
      "check": "test",
      "why_check": "Успешная запись out с free_after=0 и корректным эффектом free_minus_qty доказывает, что точное списание до нуля разрешено, а не считается нехваткой.",
      "expect": [
        {
          "match": {
            "event": "APP.APPLIED",
            "detail.op": "out",
            "detail.effect": "free_minus_qty",
            "detail.free_after": 0,
            "detail.zero_allowed": true
          },
          "min": 1
        }
      ]
    },
    {
      "id": "C5",
      "text": "При нехватке свободного остатка или отсутствии товара out не проходит и ничего не меняет.",
      "check": "test",
      "why_check": "В логе должны присутствовать отказы с причинами insufficient_free и missing_stock и признаком changed=false. Отсутствие отказов с changed=true гарантирует, что неуспешный out не изменил склад.",
      "expect": [
        {
          "match": {
            "event": "APP.REJECTED",
            "detail.op": "out",
            "detail.reason": "insufficient_free",
            "detail.changed": false
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.REJECTED",
            "detail.op": "out",
            "detail.reason": "missing_stock",
            "detail.changed": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.REJECTED",
            "detail.op": "out",
            "detail.changed": true
          }
        }
      ]
    },
    {
      "id": "C6",
      "text": "Out не может использовать зарезервированное количество для покрытия нехватки свободного остатка.",
      "check": "test",
      "why_check": "Отказ insufficient_free при свободном остатке меньше требуемого, наличии положительного резерва и free_sufficient=false показывает, что резерв не учитывается как доступный. Отсутствие успешных out с used_reserved=true или free_sufficient=false исключает обход резерва.",
      "expect": [
        {
          "match": {
            "event": "APP.REJECTED",
            "detail.op": "out",
            "detail.reason": "insufficient_free",
            "detail.free_sufficient": false,
            "detail.reserved_positive": true,
            "detail.changed": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.APPLIED",
            "detail.op": "out",
            "detail.used_reserved": true
          }
        },
        {
          "none": {
            "event": "APP.APPLIED",
            "detail.op": "out",
            "detail.free_sufficient": false
          }
        }
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C7",
      "text": "Успешный reserve переносит ровно qty из свободного остатка в резерв и активирует резерв с указанным id.",
      "check": "test",
      "why_check": "Запись показывает уменьшение free, увеличение reserved, признак точного переноса, неотрицательные итоговые остатки и активный резерв с существующим id. Запреты противоположных дельт и неточного переноса исключают частичный или несбалансированный перенос.",
      "expect": [
        {
          "match": {
            "event": "APP.APPLIED",
            "detail.op": "reserve",
            "detail.id": {"exists": true},
            "detail.effect": "free_to_reserved_qty",
            "detail.exact_transfer": true,
            "detail.free_delta": {"lt": 0},
            "detail.reserved_delta": {"gt": 0},
            "detail.free_after": {"gte": 0},
            "detail.reserved_after": {"gte": 0},
            "detail.reservation_active": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.APPLIED",
            "detail.op": "reserve",
            "detail.effect": {"ne": "free_to_reserved_qty"}
          }
        },
        {
          "none": {
            "event": "APP.APPLIED",
            "detail.op": "reserve",
            "detail.exact_transfer": false
          }
        },
        {
          "none": {
            "event": "APP.APPLIED",
            "detail.op": "reserve",
            "detail.free_delta": {"gte": 0}
          }
        },
        {
          "none": {
            "event": "APP.APPLIED",
            "detail.op": "reserve",
            "detail.reserved_delta": {"lte": 0}
          }
        },
        {
          "none": {
            "event": "APP.APPLIED",
            "detail.op": "reserve",
            "detail.reservation_active": false
          }
        },
        {
          "none": {
            "event": "APP.APPLIED",
            "detail.op": "reserve",
            "detail.free_after": {"lt": 0}
          }
        }
      ]
    },
    {
      "id": "C8",
      "text": "Reserve не проходит при нехватке свободного остатка, отсутствии товара или уже действующем id, и такой отказ не меняет склад.",
      "check": "test",
      "why_check": "Должны быть видны все три причины отказа: insufficient_free, missing_stock и duplicate_active_id, каждая с changed=false. Отсутствие отказов reserve с changed=true доказывает неизменность состояния.",
      "expect": [
        {
          "match": {
            "event": "APP.REJECTED",
            "detail.op": "reserve",
            "detail.reason": "insufficient_free",
            "detail.changed": false
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.REJECTED",
            "detail.op": "reserve",
            "detail.reason": "missing_stock",
            "detail.changed": false
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.REJECTED",
            "detail.op": "reserve",
            "detail.reason": "duplicate_active_id",
            "detail.changed": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.REJECTED",
            "detail.op": "reserve",
            "detail.changed": true
          }
        }
      ]
    },
    {
      "id": "C9",
      "text": "После отмены резерва тот же id снова можно использовать, поскольку запрет относится только к действующему резерву.",
      "check": "test",
      "why_check": "Успешный reserve с reused_after_cancel=true доказывает, что ранее отменённый id не считается действующим и не блокирует новое резервирование.",
      "expect": [
        {
          "match": {
            "event": "APP.APPLIED",
            "detail.op": "reserve",
            "detail.reused_after_cancel": true,
            "detail.exact_transfer": true,
            "detail.reservation_active": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.APPLIED",
            "detail.op": "reserve",
            "detail.reused_after_cancel": true,
            "detail.exact_transfer": false
          }
        }
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C10",
      "text": "Успешный cancel возвращает всё количество действующего резерва в свободный остаток и снимает резерв.",
      "check": "test",
      "why_check": "Запись показывает положительную дельту free, отрицательную дельту reserved, точный возврат положительного returned_qty, неотрицательные итоги и reservation_active=false. Запреты неверных дельт и сохранения активности доказывают полный возврат и удаление резерва.",
      "expect": [
        {
          "match": {
            "event": "APP.APPLIED",
            "detail.op": "cancel",
            "detail.id": {"exists": true},
            "detail.effect": "reserved_to_free_qty",
            "detail.exact_return": true,
            "detail.returned_qty": {"gt": 0},
            "detail.free_delta": {"gt": 0},
            "detail.reserved_delta": {"lt": 0},
            "detail.free_after": {"gte": 0},
            "detail.reserved_after": {"gte": 0},
            "detail.reservation_active": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.APPLIED",
            "detail.op": "cancel",
            "detail.effect": {"ne": "reserved_to_free_qty"}
          }
        },
        {
          "none": {
            "event": "APP.APPLIED",
            "detail.op": "cancel",
            "detail.exact_return": false
          }
        },
        {
          "none": {
            "event": "APP.APPLIED",
            "detail.op": "cancel",
            "detail.free_delta": {"lte": 0}
          }
        },
        {
          "none": {
            "event": "APP.APPLIED",
            "detail.op": "cancel",
            "detail.reserved_delta": {"gte": 0}
          }
        },
        {
          "none": {
            "event": "APP.APPLIED",
            "detail.op": "cancel",
            "detail.reservation_active": true
          }
        }
      ]
    },
    {
      "id": "C11",
      "text": "Cancel без действующего резерва с указанным id не проходит и ничего не меняет.",
      "check": "test",
      "why_check": "Отказ no_active_reservation с changed=false подтверждает обработку отсутствующего или уже снятого резерва. Отсутствие отказов cancel с changed=true гарантирует, что склад не был изменён.",
      "expect": [
        {
          "match": {
            "event": "APP.REJECTED",
            "detail.op": "cancel",
            "detail.reason": "no_active_reservation",
            "detail.changed": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.REJECTED",
            "detail.op": "cancel",
            "detail.changed": true
          }
        }
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C12",
      "text": "Каждая непрошедшая операция помечена как включённая в failed, а каждая прошедшая — как не включённая.",
      "check": "test",
      "why_check": "Записи отклонённых операций имеют in_failed=true, записи применённых — in_failed=false. Запрет противоположных значений исключает пропуск отказа или включение успешной операции.",
      "expect": [
        {
          "match": {
            "event": "APP.REJECTED",
            "detail.index": {"gte": 0},
            "detail.in_failed": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.REJECTED",
            "detail.in_failed": false
          }
        },
        {
          "match": {
            "event": "APP.APPLIED",
            "detail.index": {"gte": 0},
            "detail.in_failed": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.APPLIED",
            "detail.in_failed": true
          }
        }
      ]
    },
    {
      "id": "C13",
      "text": "Итоговый failed содержит ровно номера отклонённых операций, не содержит успешных, не имеет дублей, отсчитывается с нуля и упорядочен по возрастанию.",
      "check": "test",
      "why_check": "Итоговая запись результата содержит сверку множеств failed с отклонёнными и успешными операциями, а также признаки сортировки, уникальности и нумерации с нуля. Наличие непустого failed и запрет ложных признаков доказывают корректность при ошибках.",
      "expect": [
        {
          "match": {
            "event": "APP.RESULT",
            "detail.failed_count": {"gt": 0},
            "detail.failed_equals_rejected": true,
            "detail.failed_excludes_applied": true,
            "detail.failed_sorted": true,
            "detail.failed_unique": true,
            "detail.failed_zero_based": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.RESULT",
            "detail.failed_equals_rejected": false
          }
        },
        {
          "none": {
            "event": "APP.RESULT",
            "detail.failed_excludes_applied": false
          }
        },
        {
          "none": {
            "event": "APP.RESULT",
            "detail.failed_sorted": false
          }
        },
        {
          "none": {
            "event": "APP.RESULT",
            "detail.failed_unique": false
          }
        },
        {
          "none": {
            "event": "APP.RESULT",
            "detail.failed_zero_based": false
          }
        }
      ]
    },
    {
      "id": "C14",
      "text": "Если все операции прошли, итоговый failed пуст.",
      "check": "test",
      "why_check": "Запись результата для полностью успешного прогона имеет failed_count=0 и подтверждённые признаки равенства множеству отклонённых операций и исключения успешных. Это доказывает, что успешные операции не попадают в failed.",
      "expect": [
        {
          "match": {
            "event": "APP.RESULT",
            "detail.failed_count": 0,
            "detail.failed_equals_rejected": true,
            "detail.failed_excludes_applied": true,
            "detail.failed_sorted": true,
            "detail.failed_unique": true,
            "detail.failed_zero_based": true
          },
          "min": 1
        }
      ]
    }
  ]
}
>>>

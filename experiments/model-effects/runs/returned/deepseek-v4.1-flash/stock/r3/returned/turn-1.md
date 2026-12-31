<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 879, "completion_tokens": 13840, "total_tokens": 14719, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 9481}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00843585, "allowance": 0.00506151, "tokens": {"input": 879, "output": 13840, "reasoning": 9481, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Каждая успешно выполненная операция in увеличивает свободный остаток на величину qty, не изменяет резерв и не делает остатки отрицательными.",
      "check": "test",
      "why_check": "В записи APP.OP для применённого in фиксируются фактические изменения free_delta и reserved_delta, итоговые остатки free_after и reserved_after, а также признак qty_balanced, означающий равенство |free_delta| величине qty. Проверки запрещают любые расхождения.",
      "expect": [
        {
          "none": {
            "event": "APP.OP",
            "detail.op": "in",
            "detail.outcome": "applied",
            "detail.free_delta": {"lte": 0}
          }
        },
        {
          "none": {
            "event": "APP.OP",
            "detail.op": "in",
            "detail.outcome": "applied",
            "detail.reserved_delta": {"ne": 0}
          }
        },
        {
          "none": {
            "event": "APP.OP",
            "detail.op": "in",
            "detail.outcome": "applied",
            "detail.qty_balanced": false
          }
        },
        {
          "none": {
            "event": "APP.OP",
            "detail.op": "in",
            "detail.outcome": "applied",
            "detail.free_after": {"lt": 0}
          }
        },
        {
          "none": {
            "event": "APP.OP",
            "detail.op": "in",
            "detail.outcome": "applied",
            "detail.reserved_after": {"lt": 0}
          }
        }
      ]
    },
    {
      "id": "C2",
      "text": "Операция in не отклоняется, в том числе для товара, которого не было до операции; при отсутствующем товаре создаётся запись склада.",
      "check": "test",
      "why_check": "В логе каждой попытки in фиксируется outcome, а также sku_existed и sku_created. Ни одна допустимая in не может иметь outcome failed, а применённая in для отсутствовавшего SKU обязана иметь sku_created=true.",
      "expect": [
        {
          "none": {
            "event": "APP.OP",
            "detail.op": "in",
            "detail.outcome": "failed"
          }
        },
        {
          "none": {
            "event": "APP.OP",
            "detail.op": "in",
            "detail.outcome": "applied",
            "detail.sku_existed": false,
            "detail.sku_created": false
          }
        }
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C1",
      "text": "Успешная операция out списывает ровно qty только из свободного остатка и не допускает отрицательного свободного остатка.",
      "check": "test",
      "why_check": "Запись APP.OP для применённого out содержит free_delta, reserved_delta, free_after и qty_balanced. Запрещены положительная или нулевая дельта free, изменение резерва, несовпадение дельты с qty и отрицательный итоговый остаток.",
      "expect": [
        {
          "none": {
            "event": "APP.OP",
            "detail.op": "out",
            "detail.outcome": "applied",
            "detail.free_delta": {"gte": 0}
          }
        },
        {
          "none": {
            "event": "APP.OP",
            "detail.op": "out",
            "detail.outcome": "applied",
            "detail.reserved_delta": {"ne": 0}
          }
        },
        {
          "none": {
            "event": "APP.OP",
            "detail.op": "out",
            "detail.outcome": "applied",
            "detail.qty_balanced": false
          }
        },
        {
          "none": {
            "event": "APP.OP",
            "detail.op": "out",
            "detail.outcome": "applied",
            "detail.free_after": {"lt": 0}
          }
        }
      ]
    },
    {
      "id": "C2",
      "text": "Операция out проходит тогда и только тогда, когда свободного остатка достаточно; при нехватке или отсутствии товара она не проходит.",
      "check": "test",
      "why_check": "Перед попыткой out в detail.sufficient_free фиксируется, может ли существующий свободный остаток покрыть qty. Лог не должен содержать успешную out при sufficient_free=false или неуспешную out при sufficient_free=true.",
      "expect": [
        {
          "none": {
            "event": "APP.OP",
            "detail.op": "out",
            "detail.outcome": "applied",
            "detail.sufficient_free": false
          }
        },
        {
          "none": {
            "event": "APP.OP",
            "detail.op": "out",
            "detail.outcome": "failed",
            "detail.sufficient_free": true
          }
        }
      ]
    },
    {
      "id": "C3",
      "text": "Списание всего свободного остатка до нуля разрешено и должно проходить.",
      "check": "test",
      "why_check": "Если товар существует и qty в точности равен свободному остатку, в логе выставляется qty_equals_free=true. Ни одна такая out не может быть отклонена.",
      "expect": [
        {
          "none": {
            "event": "APP.OP",
            "detail.op": "out",
            "detail.outcome": "failed",
            "detail.qty_equals_free": true
          }
        }
      ]
    },
    {
      "id": "C4",
      "text": "Не прошедшая операция out не изменяет ни свободный остаток, ни резерв.",
      "check": "test",
      "why_check": "Для каждой failed-записи APP.OP фиксируются changed и дельты. У отклонённой out changed должно быть false, а обе дельты — нулевыми.",
      "expect": [
        {
          "none": {
            "event": "APP.OP",
            "detail.op": "out",
            "detail.outcome": "failed",
            "detail.changed": true
          }
        },
        {
          "none": {
            "event": "APP.OP",
            "detail.op": "out",
            "detail.outcome": "failed",
            "detail.free_delta": {"ne": 0}
          }
        },
        {
          "none": {
            "event": "APP.OP",
            "detail.op": "out",
            "detail.outcome": "failed",
            "detail.reserved_delta": {"ne": 0}
          }
        }
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C1",
      "text": "Успешная reserve переносит ровно qty из свободного остатка в резерв только при отсутствии действующего резерва с тем же id и при достаточном свободном остатке.",
      "check": "test",
      "why_check": "В записи применённой reserve видны sufficient_free, reservation_active_before, free_delta, reserved_delta, итоговые остатки и qty_balanced. Проверки запрещают успех при нехватке, повторном id, неверном направлении или размере переноса и при отрицательном остатке.",
      "expect": [
        {
          "none": {
            "event": "APP.OP",
            "detail.op": "reserve",
            "detail.outcome": "applied",
            "detail.sufficient_free": false
          }
        },
        {
          "none": {
            "event": "APP.OP",
            "detail.op": "reserve",
            "detail.outcome": "applied",
            "detail.reservation_active_before": true
          }
        },
        {
          "none": {
            "event": "APP.OP",
            "detail.op": "reserve",
            "detail.outcome": "applied",
            "detail.free_delta": {"gte": 0}
          }
        },
        {
          "none": {
            "event": "APP.OP",
            "detail.op": "reserve",
            "detail.outcome": "applied",
            "detail.reserved_delta": {"lte": 0}
          }
        },
        {
          "none": {
            "event": "APP.OP",
            "detail.op": "reserve",
            "detail.outcome": "applied",
            "detail.qty_balanced": false
          }
        },
        {
          "none": {
            "event": "APP.OP",
            "detail.op": "reserve",
            "detail.outcome": "applied",
            "detail.free_after": {"lt": 0}
          }
        },
        {
          "none": {
            "event": "APP.OP",
            "detail.op": "reserve",
            "detail.outcome": "applied",
            "detail.reserved_after": {"lt": 0}
          }
        }
      ]
    },
    {
      "id": "C2",
      "text": "reserve отклоняется, если товара нет либо свободного остатка недостаточно, а также если такой id уже действует.",
      "check": "test",
      "why_check": "В логе для reserve фиксируются sufficient_free и reservation_active_before. Единственное допустимое сочетание для успеха — sufficient_free=true и reservation_active_before=false; любое другое сочетание обязано приводить к failed.",
      "expect": [
        {
          "none": {
            "event": "APP.OP",
            "detail.op": "reserve",
            "detail.outcome": "failed",
            "detail.sufficient_free": true,
            "detail.reservation_active_before": false
          }
        }
      ]
    },
    {
      "id": "C3",
      "text": "Резервирование всего свободного остатка при свободном id разрешено.",
      "check": "test",
      "why_check": "При точном совпадении qty со свободным остатком выставляется qty_equals_free=true. Если id не действует, такая reserve не может быть отклонена.",
      "expect": [
        {
          "none": {
            "event": "APP.OP",
            "detail.op": "reserve",
            "detail.outcome": "failed",
            "detail.qty_equals_free": true,
            "detail.reservation_active_before": false
          }
        }
      ]
    },
    {
      "id": "C4",
      "text": "Не прошедшая reserve не изменяет складские остатки.",
      "check": "test",
      "why_check": "Для отклонённой reserve в логе должны отсутствовать признак changed=true и ненулевые free_delta или reserved_delta.",
      "expect": [
        {
          "none": {
            "event": "APP.OP",
            "detail.op": "reserve",
            "detail.outcome": "failed",
            "detail.changed": true
          }
        },
        {
          "none": {
            "event": "APP.OP",
            "detail.op": "reserve",
            "detail.outcome": "failed",
            "detail.free_delta": {"ne": 0}
          }
        },
        {
          "none": {
            "event": "APP.OP",
            "detail.op": "reserve",
            "detail.outcome": "failed",
            "detail.reserved_delta": {"ne": 0}
          }
        }
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C1",
      "text": "Успешная cancel возвращает ровно qty из резерва в свободный остаток и прекращает действие соответствующего резерва.",
      "check": "test",
      "why_check": "В применённой cancel фиксируются reservation_active_before, free_delta, reserved_delta, qty_balanced, итоговые остатки и reservation_closed. Проверки требуют наличия действующего резерва до отмены, правильного направления и размера переноса, неотрицательных остатков и закрытия резерва.",
      "expect": [
        {
          "none": {
            "event": "APP.OP",
            "detail.op": "cancel",
            "detail.outcome": "applied",
            "detail.reservation_active_before": false
          }
        },
        {
          "none": {
            "event": "APP.OP",
            "detail.op": "cancel",
            "detail.outcome": "applied",
            "detail.free_delta": {"lte": 0}
          }
        },
        {
          "none": {
            "event": "APP.OP",
            "detail.op": "cancel",
            "detail.outcome": "applied",
            "detail.reserved_delta": {"gte": 0}
          }
        },
        {
          "none": {
            "event": "APP.OP",
            "detail.op": "cancel",
            "detail.outcome": "applied",
            "detail.qty_balanced": false
          }
        },
        {
          "none": {
            "event": "APP.OP",
            "detail.op": "cancel",
            "detail.outcome": "applied",
            "detail.free_after": {"lt": 0}
          }
        },
        {
          "none": {
            "event": "APP.OP",
            "detail.op": "cancel",
            "detail.outcome": "applied",
            "detail.reserved_after": {"lt": 0}
          }
        },
        {
          "none": {
            "event": "APP.OP",
            "detail.op": "cancel",
            "detail.outcome": "applied",
            "detail.reservation_closed": false
          }
        }
      ]
    },
    {
      "id": "C2",
      "text": "cancel проходит при наличии действующего резерва и отклоняется при его отсутствии.",
      "check": "test",
      "why_check": "Перед cancel в reservation_active_before фиксируется наличие резерва. Успешная cancel не может иметь false, а отклонённая — true.",
      "expect": [
        {
          "none": {
            "event": "APP.OP",
            "detail.op": "cancel",
            "detail.outcome": "failed",
            "detail.reservation_active_before": true
          }
        }
      ]
    },
    {
      "id": "C3",
      "text": "Не прошедшая cancel не изменяет остатки и состояние резервов.",
      "check": "test",
      "why_check": "Для failed-записи cancel отсутствие изменений видно по changed=false и нулевым free_delta и reserved_delta.",
      "expect": [
        {
          "none": {
            "event": "APP.OP",
            "detail.op": "cancel",
            "detail.outcome": "failed",
            "detail.changed": true
          }
        },
        {
          "none": {
            "event": "APP.OP",
            "detail.op": "cancel",
            "detail.outcome": "failed",
            "detail.free_delta": {"ne": 0}
          }
        },
        {
          "none": {
            "event": "APP.OP",
            "detail.op": "cancel",
            "detail.outcome": "failed",
            "detail.reserved_delta": {"ne": 0}
          }
        }
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C1",
      "text": "Каждая операция получает индекс от нуля и ровно один результат applied либо failed в логе.",
      "check": "test",
      "why_check": "В каждой записи APP.OP присутствуют index и outcome, а итоговая запись APP.RESULT подтверждает, что все входные операции были залогированы и что нумерация начинается с нуля. Запрещены отсутствующие поля и отрицательные индексы.",
      "expect": [
        {
          "match": {
            "event": "APP.RESULT",
            "detail.all_ops_logged": true,
            "detail.index_base": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.RESULT",
            "detail.all_ops_logged": false
          }
        },
        {
          "none": {
            "event": "APP.RESULT",
            "detail.index_base": {"ne": 0}
          }
        },
        {
          "none": {
            "event": "APP.OP",
            "detail.index": {"exists": false}
          }
        },
        {
          "none": {
            "event": "APP.OP",
            "detail.outcome": {"exists": false}
          }
        },
        {
          "none": {
            "event": "APP.OP",
            "detail.index": {"lt": 0}
          }
        }
      ]
    },
    {
      "id": "C2",
      "text": "Номера в failed уникальны и расположены строго по возрастанию.",
      "check": "test",
      "why_check": "Итоговая запись APP.RESULT вычисляет и фиксирует флаги failed_sorted и failed_unique. Они обязаны присутствовать со значением true и нигде не могут быть false.",
      "expect": [
        {
          "match": {
            "event": "APP.RESULT",
            "detail.failed_sorted": true,
            "detail.failed_unique": true
          },
          "min": 1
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
        }
      ]
    },
    {
      "id": "C3",
      "text": "Массив failed в выходном результате совпадает с множеством операций, получивших failed в логе: каждая неуспешная операция включена, ни одна успешная не включена.",
      "check": "test",
      "why_check": "После формирования выходного результата запись APP.RESULT фиксирует результат сверки списка failed с outcome всех APP.OP. Флаги failed_matches_output, all_failed_ops_listed и failed_excludes_applied должны быть true; любое их значение false запрещено.",
      "expect": [
        {
          "match": {
            "event": "APP.RESULT",
            "detail.failed_matches_output": true,
            "detail.all_failed_ops_listed": true,
            "detail.failed_excludes_applied": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.RESULT",
            "detail.failed_matches_output": false
          }
        },
        {
          "none": {
            "event": "APP.RESULT",
            "detail.all_failed_ops_listed": false
          }
        },
        {
          "none": {
            "event": "APP.RESULT",
            "detail.failed_excludes_applied": false
          }
        }
      ]
    }
  ]
}
>>>

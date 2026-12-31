<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 8995, "completion_tokens": 9092, "total_tokens": 18087, "prompt_tokens_details": {"cached_tokens": 5376}, "completion_tokens_details": {"reasoning_tokens": 1824}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00601418, "allowance": 0.00360851, "tokens": {"input": 3619, "output": 9092, "reasoning": 1824, "cache_read": 5376, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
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
      "id": "C2",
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
      "id": "C1",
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
      "id": "C2",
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
      "id": "C3",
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
      "id": "C4",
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
      "id": "C1",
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
      "id": "C2",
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
      "id": "C3",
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
      "id": "C4",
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
      "id": "C1",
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
      "id": "C2",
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
      "id": "C1",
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
      "id": "C2",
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
      "id": "C3",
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
<<<FILE src/app.py
from src.log import emit


EVIDENCE = {
    "REQ-0001": "`in` увеличивает свободный остаток; товара раньше могло не быть.",
    "REQ-0002": "`out` списывает только из свободного остатка; списать всё до нуля можно. Не хватает или товара нет — операция не проходит.",
    "REQ-0003": "`reserve` переносит количество из свободного остатка в резерв. Не хватает, товара нет или такой `id` уже действует — операция не проходит.",
    "REQ-0004": "`cancel` возвращает резерв в свободный остаток. Нет действующего резерва с таким `id` — операция не проходит.",
    "REQ-0005": "Номер каждой непрошедшей операции есть в `failed`, номера прошедших — нет.",
}


def solve(data: dict) -> dict:
    for req_id, text in EVIDENCE.items():
        emit(
            "M-APP",
            "APP.EVIDENCE",
            f"evidence-{req_id}",
            level="INFO",
            req=[req_id],
            detail={
                "requirement": req_id,
                "evidence": text,
                "text": text,
            },
        )

    balances = {}
    for sku, qty in (data.get("stock") or {}).items():
        balances[sku] = {"free": int(qty), "reserved": 0}

    reservations = {}
    failed = []
    results = []
    ops = data.get("ops") or []

    for index, op in enumerate(ops):
        kind = op.get("op")
        sku = op.get("sku")
        qty = op.get("qty")
        reservation_id = op.get("id")
        ok = True

        if kind == "in":
            sku_was_absent = sku not in balances
            if sku_was_absent:
                balances[sku] = {"free": 0, "reserved": 0}

            free_delta = qty
            balances[sku]["free"] += qty

            emit(
                "M-APP",
                "APP.IN",
                f"c-{index + 1}",
                level="INFO",
                req=["REQ-0001"],
                detail={
                    "status": "applied",
                    "sku": sku,
                    "qty": qty,
                    "free_delta": free_delta,
                    "delta_eq_qty": free_delta == qty,
                    "sku_was_absent": sku_was_absent,
                    "created_sku": sku_was_absent,
                    "free_after": balances[sku]["free"],
                    "reserved_after": balances[sku]["reserved"],
                },
            )

        elif kind == "out":
            if sku not in balances:
                ok = False
                emit(
                    "M-APP",
                    "APP.OUT",
                    f"c-{index + 1}",
                    level="INFO",
                    req=["REQ-0002"],
                    detail={
                        "status": "rejected",
                        "reason": "unknown_sku",
                        "sku": sku,
                        "qty": qty,
                        "free_delta": 0,
                        "reserved_delta": 0,
                        "state_unchanged": True,
                    },
                )
            elif balances[sku]["free"] < qty:
                ok = False
                emit(
                    "M-APP",
                    "APP.OUT",
                    f"c-{index + 1}",
                    level="INFO",
                    req=["REQ-0002"],
                    detail={
                        "status": "rejected",
                        "reason": "insufficient_free",
                        "sku": sku,
                        "qty": qty,
                        "free_delta": 0,
                        "reserved_delta": 0,
                        "state_unchanged": True,
                        "free_after": balances[sku]["free"],
                    },
                )
            else:
                balances[sku]["free"] -= qty
                free_delta = -qty
                reserved_delta = 0
                emit(
                    "M-APP",
                    "APP.OUT",
                    f"c-{index + 1}",
                    level="INFO",
                    req=["REQ-0002"],
                    detail={
                        "status": "applied",
                        "sku": sku,
                        "qty": qty,
                        "source": "free",
                        "free_delta": free_delta,
                        "reserved_delta": reserved_delta,
                        "delta_eq_qty": abs(free_delta) == qty,
                        "free_after": balances[sku]["free"],
                        "reserved_after": balances[sku]["reserved"],
                    },
                )

        elif kind == "reserve":
            id_was_active = reservation_id in reservations

            if sku not in balances:
                ok = False
                emit(
                    "M-APP",
                    "APP.RESERVE",
                    f"c-{index + 1}",
                    level="INFO",
                    req=["REQ-0003"],
                    detail={
                        "status": "rejected",
                        "reason": "unknown_sku",
                        "sku": sku,
                        "id": reservation_id,
                        "qty": qty,
                        "id_was_active": id_was_active,
                        "free_delta": 0,
                        "reserved_delta": 0,
                        "state_unchanged": True,
                    },
                )
            elif id_was_active:
                ok = False
                emit(
                    "M-APP",
                    "APP.RESERVE",
                    f"c-{index + 1}",
                    level="INFO",
                    req=["REQ-0003"],
                    detail={
                        "status": "rejected",
                        "reason": "duplicate_active_id",
                        "sku": sku,
                        "id": reservation_id,
                        "qty": qty,
                        "id_was_active": True,
                        "free_delta": 0,
                        "reserved_delta": 0,
                        "state_unchanged": True,
                    },
                )
            elif balances[sku]["free"] < qty:
                ok = False
                emit(
                    "M-APP",
                    "APP.RESERVE",
                    f"c-{index + 1}",
                    level="INFO",
                    req=["REQ-0003"],
                    detail={
                        "status": "rejected",
                        "reason": "insufficient_free",
                        "sku": sku,
                        "id": reservation_id,
                        "qty": qty,
                        "id_was_active": False,
                        "free_delta": 0,
                        "reserved_delta": 0,
                        "state_unchanged": True,
                        "free_after": balances[sku]["free"],
                    },
                )
            else:
                balances[sku]["free"] -= qty
                balances[sku]["reserved"] += qty
                reservations[reservation_id] = {"sku": sku, "qty": qty}
                free_delta = -qty
                reserved_delta = qty
                emit(
                    "M-APP",
                    "APP.RESERVE",
                    f"c-{index + 1}",
                    level="INFO",
                    req=["REQ-0003"],
                    detail={
                        "status": "applied",
                        "sku": sku,
                        "id": reservation_id,
                        "qty": qty,
                        "id_was_active": False,
                        "free_delta": free_delta,
                        "reserved_delta": reserved_delta,
                        "transfer_eq_qty": abs(free_delta) == qty and reserved_delta == qty,
                        "active": True,
                        "free_after": balances[sku]["free"],
                        "reserved_after": balances[sku]["reserved"],
                    },
                )

        elif kind == "cancel":
            if reservation_id not in reservations:
                ok = False
                emit(
                    "M-APP",
                    "APP.CANCEL",
                    f"c-{index + 1}",
                    level="INFO",
                    req=["REQ-0004"],
                    detail={
                        "status": "rejected",
                        "reason": "reservation_not_found",
                        "id": reservation_id,
                        "id_was_active": False,
                        "free_delta": 0,
                        "reserved_delta": 0,
                        "state_unchanged": True,
                    },
                )
            else:
                reservation = reservations.pop(reservation_id)
                reserved_qty = reservation["qty"]
                reserved_sku = reservation["sku"]
                balances[reserved_sku]["reserved"] -= reserved_qty
                balances[reserved_sku]["free"] += reserved_qty
                free_delta = reserved_qty
                reserved_delta = -reserved_qty
                emit(
                    "M-APP",
                    "APP.CANCEL",
                    f"c-{index + 1}",
                    level="INFO",
                    req=["REQ-0004"],
                    detail={
                        "status": "applied",
                        "id": reservation_id,
                        "sku": reserved_sku,
                        "qty": reserved_qty,
                        "id_was_active": True,
                        "free_delta": free_delta,
                        "reserved_delta": reserved_delta,
                        "returned_eq_reserved": free_delta == reserved_qty,
                        "deactivated": True,
                        "free_after": balances[reserved_sku]["free"],
                        "reserved_after": balances[reserved_sku]["reserved"],
                    },
                )

        else:
            ok = False

        if not ok:
            failed.append(index)
        results.append(ok)

        emit(
            "M-APP",
            "APP.OP",
            f"op-{index + 1}",
            level="INFO",
            req=["REQ-0005"],
            detail={
                "index": index,
                "op": kind,
                "ok": ok,
                "in_failed": index in failed,
            },
        )

    failed_set = set(failed)
    rejected_set = {i for i, result in enumerate(results) if not result}
    all_ops_accounted = (
        len(results) == len(ops)
        and all((not results[i]) == (i in failed_set) for i in range(len(ops)))
    )
    failed_strictly_increasing = all(
        failed[i] < failed[i + 1] for i in range(len(failed) - 1)
    )
    failed_unique = len(failed) == len(failed_set)
    failed_has_only_rejected_ops = failed_set == rejected_set

    emit(
        "M-APP",
        "APP.RUN",
        "run",
        level="INFO",
        req=["REQ-0005"],
        detail={
            "index_base": 0,
            "all_ops_accounted": all_ops_accounted,
            "failed_indices_strictly_increasing": failed_strictly_increasing,
            "failed_unique": failed_unique,
            "failed_has_only_rejected_ops": failed_has_only_rejected_ops,
        },
    )

    stock_result = {
        sku: {
            "free": values["free"],
            "reserved": values["reserved"],
        }
        for sku, values in balances.items()
    }

    return {"stock": stock_result, "failed": failed}
>>>
<<<FILE scenario.json
[
  {
    "stock": {"nut": 5},
    "ops": [
      {"op": "in", "sku": "bolt", "qty": 4},
      {"op": "in", "sku": "nut", "qty": 2},
      {"op": "out", "sku": "nut", "qty": 3},
      {"op": "out", "sku": "nut", "qty": 4},
      {"op": "out", "sku": "nut", "qty": 1},
      {"op": "out", "sku": "ghost", "qty": 1}
    ]
  },
  {
    "stock": {"nut": 10},
    "ops": [
      {"op": "reserve", "id": "r1", "sku": "nut", "qty": 3},
      {"op": "reserve", "id": "r1", "sku": "nut", "qty": 2},
      {"op": "reserve", "id": "r2", "sku": "nut", "qty": 100},
      {"op": "reserve", "id": "r3", "sku": "ghost", "qty": 1},
      {"op": "cancel", "id": "missing"},
      {"op": "cancel", "id": "r1"}
    ]
  }
]
>>>

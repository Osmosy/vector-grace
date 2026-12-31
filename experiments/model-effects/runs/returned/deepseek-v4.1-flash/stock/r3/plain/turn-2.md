<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 5613, "completion_tokens": 8644, "total_tokens": 14257, "prompt_tokens_details": {"cached_tokens": 768}, "completion_tokens_details": {"reasoning_tokens": 6075}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00591545, "allowance": 0.00354927, "tokens": {"input": 4845, "output": 8644, "reasoning": 6075, "cache_read": 768, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from src.log import emit


def solve(data: dict) -> dict:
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

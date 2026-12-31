<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 5133, "completion_tokens": 10544, "total_tokens": 15677, "cached_tokens": 0, "prompt_cache_hit_tokens": 0, "prompt_cache_miss_tokens": 5133, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 7551}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0141927, "allowance": 0.00851562, "tokens": {"input": 5133, "output": 10544, "reasoning": 7551, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from src.log import emit


def compute(data):
    stock = {}
    for sku, qty in (data.get("stock") or {}).items():
        stock[sku] = {"free": qty, "reserved": 0}

    active = {}
    failed = []

    for index, op in enumerate(data.get("ops") or []):
        kind = op.get("op")
        sku = op.get("sku")
        qty = op.get("qty")
        reserve_id = op.get("id")

        if kind == "in":
            if sku not in stock:
                stock[sku] = {"free": 0, "reserved": 0}
            stock[sku]["free"] += qty

        elif kind == "out":
            if sku not in stock or stock[sku]["free"] < qty:
                failed.append(index)
            else:
                stock[sku]["free"] -= qty

        elif kind == "reserve":
            if (
                sku not in stock
                or reserve_id in active
                or stock[sku]["free"] < qty
            ):
                failed.append(index)
            else:
                stock[sku]["free"] -= qty
                stock[sku]["reserved"] += qty
                active[reserve_id] = {"sku": sku, "qty": qty}

        elif kind == "cancel":
            if reserve_id not in active:
                failed.append(index)
            else:
                reservation = active.pop(reserve_id)
                reserved_sku = reservation["sku"]
                reserved_qty = reservation["qty"]
                stock[reserved_sku]["free"] += reserved_qty
                stock[reserved_sku]["reserved"] -= reserved_qty

        else:
            failed.append(index)

    return {"stock": stock, "failed": failed}


def prove(data, result):
    stock = {}
    for sku, qty in (data.get("stock") or {}).items():
        stock[sku] = {"free": qty, "reserved": 0}

    active = {}
    expected_failed = []

    result_stock = result.get("stock", {})
    actual_failed = list(result.get("failed", []))
    actual_failed_set = set(actual_failed)

    for index, op in enumerate(data.get("ops") or []):
        kind = op.get("op")
        sku = op.get("sku")
        qty = op.get("qty")
        reserve_id = op.get("id")

        reason = None
        success = False

        if kind == "in":
            success = True

        elif kind == "out":
            if sku not in stock:
                reason = "unknown_sku"
            elif stock[sku]["free"] < qty:
                reason = "insufficient_free"
            else:
                success = True

        elif kind == "reserve":
            if sku not in stock:
                reason = "unknown_sku"
            elif reserve_id in active:
                reason = "duplicate_active_id"
            elif stock[sku]["free"] < qty:
                reason = "insufficient_free"
            else:
                success = True

        elif kind == "cancel":
            if reserve_id not in active:
                reason = "no_active_reservation"
            else:
                success = True

        else:
            reason = "unknown_op"

        if success:
            if kind == "in":
                created = sku not in stock
                if created:
                    stock[sku] = {"free": 0, "reserved": 0}
                free_before = stock[sku]["free"]
                stock[sku]["free"] += qty
                free_after = stock[sku]["free"]
                emit(
                    "M-APP",
                    "APP.IN.APPLIED",
                    "c-1",
                    level="INFO",
                    req=["REQ-0001"],
                    detail={
                        "index": index,
                        "sku": sku,
                        "qty": qty,
                        "created": created,
                        "free_before": free_before,
                        "free_after": free_after,
                        "free_delta": free_after - free_before,
                    },
                )

            elif kind == "out":
                free_before = stock[sku]["free"]
                reserved_before = stock[sku]["reserved"]
                stock[sku]["free"] -= qty
                free_after = stock[sku]["free"]
                reserved_after = stock[sku]["reserved"]
                emit(
                    "M-APP",
                    "APP.OUT.APPLIED",
                    "c-1",
                    level="INFO",
                    req=["REQ-0002"],
                    detail={
                        "index": index,
                        "sku": sku,
                        "qty": qty,
                        "free_before": free_before,
                        "free_after": free_after,
                        "free_delta": free_after - free_before,
                        "reserved_before": reserved_before,
                        "reserved_after": reserved_after,
                        "reserved_delta": reserved_after - reserved_before,
                    },
                )

            elif kind == "reserve":
                free_before = stock[sku]["free"]
                reserved_before = stock[sku]["reserved"]
                active_before = reserve_id in active
                stock[sku]["free"] -= qty
                stock[sku]["reserved"] += qty
                active[reserve_id] = {"sku": sku, "qty": qty}
                free_after = stock[sku]["free"]
                reserved_after = stock[sku]["reserved"]
                free_delta = free_after - free_before
                reserved_delta = reserved_after - reserved_before
                emit(
                    "M-APP",
                    "APP.RESERVE.APPLIED",
                    "c-1",
                    level="INFO",
                    req=["REQ-0003"],
                    detail={
                        "index": index,
                        "reserve_id": reserve_id,
                        "sku": sku,
                        "qty": qty,
                        "free_before": free_before,
                        "free_after": free_after,
                        "free_delta": free_delta,
                        "reserved_before": reserved_before,
                        "reserved_after": reserved_after,
                        "reserved_delta": reserved_delta,
                        "transfer_matches_qty": (
                            -free_delta == qty and reserved_delta == qty
                        ),
                        "active_before": active_before,
                        "active_after": True,
                    },
                )

            elif kind == "cancel":
                reservation = active.pop(reserve_id)
                reserved_sku = reservation["sku"]
                reserved_qty = reservation["qty"]
                free_before = stock[reserved_sku]["free"]
                reserved_before = stock[reserved_sku]["reserved"]
                stock[reserved_sku]["free"] += reserved_qty
                stock[reserved_sku]["reserved"] -= reserved_qty
                free_after = stock[reserved_sku]["free"]
                reserved_after = stock[reserved_sku]["reserved"]
                free_delta = free_after - free_before
                reserved_delta = reserved_after - reserved_before
                emit(
                    "M-APP",
                    "APP.CANCEL.APPLIED",
                    "c-1",
                    level="INFO",
                    req=["REQ-0004"],
                    detail={
                        "index": index,
                        "reserve_id": reserve_id,
                        "sku": reserved_sku,
                        "qty": reserved_qty,
                        "free_before": free_before,
                        "free_after": free_after,
                        "free_delta": free_delta,
                        "reserved_before": reserved_before,
                        "reserved_after": reserved_after,
                        "reserved_delta": reserved_delta,
                        "return_matches_qty": (
                            free_delta == reserved_qty
                            and -reserved_delta == reserved_qty
                        ),
                        "active_after": False,
                    },
                )

        else:
            expected_failed.append(index)

            free_before = 0
            reserved_before = 0
            if sku in stock:
                free_before = stock[sku]["free"]
                reserved_before = stock[sku]["reserved"]

            if kind == "out":
                shortfall = 0
                if reason == "insufficient_free":
                    shortfall = qty - free_before
                emit(
                    "M-APP",
                    "APP.OUT.REJECTED",
                    "c-1",
                    level="INFO",
                    req=["REQ-0002"],
                    detail={
                        "index": index,
                        "sku": sku,
                        "qty": qty,
                        "reason": reason,
                        "shortfall": shortfall,
                        "free_before": free_before,
                        "free_after": free_before,
                        "free_delta": 0,
                        "reserved_before": reserved_before,
                        "reserved_after": reserved_before,
                        "reserved_delta": 0,
                        "changed": False,
                    },
                )

            elif kind == "reserve":
                shortfall = 0
                if reason == "insufficient_free":
                    shortfall = qty - free_before
                emit(
                    "M-APP",
                    "APP.RESERVE.REJECTED",
                    "c-1",
                    level="INFO",
                    req=["REQ-0003"],
                    detail={
                        "index": index,
                        "reserve_id": reserve_id,
                        "sku": sku,
                        "qty": qty,
                        "reason": reason,
                        "shortfall": shortfall,
                        "free_before": free_before,
                        "free_after": free_before,
                        "free_delta": 0,
                        "reserved_before": reserved_before,
                        "reserved_after": reserved_before,
                        "reserved_delta": 0,
                        "active_before": reserve_id in active,
                        "changed": False,
                    },
                )

            elif kind == "cancel":
                active_found = reserve_id in active
                emit(
                    "M-APP",
                    "APP.CANCEL.REJECTED",
                    "c-1",
                    level="INFO",
                    req=["REQ-0004"],
                    detail={
                        "index": index,
                        "reserve_id": reserve_id,
                        "reason": reason,
                        "active_found": active_found,
                        "free_before": free_before,
                        "free_after": free_before,
                        "free_delta": 0,
                        "reserved_before": reserved_before,
                        "reserved_after": reserved_before,
                        "reserved_delta": 0,
                        "changed": False,
                    },
                )

        emit(
            "M-APP",
            "APP.OP.RESULT",
            "c-1",
            level="INFO",
            req=["REQ-0005"],
            detail={
                "index": index,
                "op": kind,
                "ok": success,
                "listed_in_failed": index in actual_failed_set,
            },
        )

    failed_unique = len(actual_failed) == len(set(actual_failed))
    failed_strictly_ascending = all(
        actual_failed[i] < actual_failed[i + 1]
        for i in range(len(actual_failed) - 1)
    )

    emit(
        "M-APP",
        "APP.RUN.RESULT",
        "c-1",
        level="INFO",
        req=["REQ-0005"],
        detail={
            "failed_serialized": str(actual_failed),
            "failed_count": len(actual_failed),
            "failed_matches_results": sorted(actual_failed) == expected_failed,
            "failed_unique": failed_unique,
            "failed_strictly_ascending": failed_strictly_ascending,
            "result_stock_matches": result_stock == stock,
        },
    )


def solve(data):
    result = compute(data)
    prove(data, result)
    return result
>>>

<<<FILE scenario.json
[
  {
    "stock": {
      "nut": 5,
      "bolt": 1
    },
    "ops": [
      {"op": "in", "sku": "nut", "qty": 2},
      {"op": "out", "sku": "nut", "qty": 1},
      {"op": "in", "sku": "gizmo", "qty": 3},
      {"op": "reserve", "id": "r1", "sku": "gizmo", "qty": 1},
      {"op": "reserve", "id": "r1", "sku": "gizmo", "qty": 1},
      {"op": "reserve", "id": "r2", "sku": "nut", "qty": 2},
      {"op": "out", "sku": "nut", "qty": 4},
      {"op": "out", "sku": "nut", "qty": 1},
      {"op": "out", "sku": "missingx", "qty": 1},
      {"op": "reserve", "id": "r3", "sku": "bolt", "qty": 2},
      {"op": "reserve", "id": "r4", "sku": "missingy", "qty": 1},
      {"op": "cancel", "id": "r1"},
      {"op": "cancel", "id": "r999"}
    ]
  }
]
>>>

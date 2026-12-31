<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 5482, "completion_tokens": 7925, "total_tokens": 13407, "prompt_cache_hit_tokens": 768, "prompt_cache_miss_tokens": 4714, "prompt_tokens_details": {"cached_tokens": 768}, "completion_tokens_details": {"reasoning_tokens": 5150}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.01092881, "allowance": 0.00655728, "tokens": {"input": 4714, "output": 7925, "reasoning": 5150, "cache_read": 768, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from src.log import emit


def solve(data: dict) -> dict:
    inventory = {}
    for sku, qty in (data.get("stock") or {}).items():
        inventory[sku] = {"free": int(qty), "reserved": 0}

    reservations = {}
    cancelled_ids = set()
    failed = []
    rejected_indices = []
    applied_indices = []

    def correlation(index):
        return f"c-{index + 1}"

    for index, operation in enumerate(data.get("ops") or []):
        op = operation.get("op")
        sku = operation.get("sku")
        qty = operation.get("qty")

        if op == "in":
            created = sku not in inventory
            if created:
                inventory[sku] = {"free": 0, "reserved": 0}

            free_before = inventory[sku]["free"]
            reserved_before = inventory[sku]["reserved"]
            inventory[sku]["free"] += qty
            free_after = inventory[sku]["free"]
            reserved_after = inventory[sku]["reserved"]

            applied_indices.append(index)
            emit(
                "M-APP",
                "APP.APPLIED",
                correlation(index),
                level="INFO",
                req=["REQ-0001", "REQ-0005"],
                detail={
                    "index": index,
                    "in_failed": False,
                    "op": "in",
                    "sku": sku,
                    "qty": qty,
                    "effect": "free_plus_qty",
                    "free_before": free_before,
                    "free_after": free_after,
                    "free_delta": free_after - free_before,
                    "free_after_nonnegative": free_after >= 0,
                    "reserved_before": reserved_before,
                    "reserved_after": reserved_after,
                    "reserved_changed": reserved_after != reserved_before,
                    "stock_created": created,
                },
            )

        elif op == "out":
            if sku not in inventory:
                failed.append(index)
                rejected_indices.append(index)
                emit(
                    "M-APP",
                    "APP.REJECTED",
                    correlation(index),
                    level="WARNING",
                    req=["REQ-0002", "REQ-0005"],
                    detail={
                        "index": index,
                        "in_failed": True,
                        "op": "out",
                        "sku": sku,
                        "qty": qty,
                        "reason": "missing_stock",
                        "changed": False,
                        "free_sufficient": False,
                        "reserved_positive": False,
                    },
                )
                continue

            free_before = inventory[sku]["free"]
            reserved_before = inventory[sku]["reserved"]

            if free_before < qty:
                failed.append(index)
                rejected_indices.append(index)
                emit(
                    "M-APP",
                    "APP.REJECTED",
                    correlation(index),
                    level="WARNING",
                    req=["REQ-0002", "REQ-0005"],
                    detail={
                        "index": index,
                        "in_failed": True,
                        "op": "out",
                        "sku": sku,
                        "qty": qty,
                        "reason": "insufficient_free",
                        "changed": False,
                        "free_before": free_before,
                        "reserved_before": reserved_before,
                        "free_sufficient": False,
                        "reserved_positive": reserved_before > 0,
                    },
                )
                continue

            inventory[sku]["free"] -= qty
            free_after = inventory[sku]["free"]
            reserved_after = inventory[sku]["reserved"]

            applied_indices.append(index)
            emit(
                "M-APP",
                "APP.APPLIED",
                correlation(index),
                level="INFO",
                req=["REQ-0002", "REQ-0005"],
                detail={
                    "index": index,
                    "in_failed": False,
                    "op": "out",
                    "sku": sku,
                    "qty": qty,
                    "effect": "free_minus_qty",
                    "free_before": free_before,
                    "free_after": free_after,
                    "free_delta": free_after - free_before,
                    "reserved_before": reserved_before,
                    "reserved_after": reserved_after,
                    "reserved_changed": reserved_after != reserved_before,
                    "free_sufficient": True,
                    "used_reserved": False,
                    "zero_allowed": free_after == 0,
                },
            )

        elif op == "reserve":
            reservation_id = operation.get("id")

            if sku not in inventory:
                reason = "missing_stock"
            elif reservation_id in reservations:
                reason = "duplicate_active_id"
            elif inventory[sku]["free"] < qty:
                reason = "insufficient_free"
            else:
                reason = None

            if reason is not None:
                failed.append(index)
                rejected_indices.append(index)
                emit(
                    "M-APP",
                    "APP.REJECTED",
                    correlation(index),
                    level="WARNING",
                    req=["REQ-0003", "REQ-0005"],
                    detail={
                        "index": index,
                        "in_failed": True,
                        "op": "reserve",
                        "sku": sku,
                        "qty": qty,
                        "id": reservation_id,
                        "reason": reason,
                        "changed": False,
                    },
                )
                continue

            free_before = inventory[sku]["free"]
            reserved_before = inventory[sku]["reserved"]
            reused_after_cancel = reservation_id in cancelled_ids

            inventory[sku]["free"] -= qty
            inventory[sku]["reserved"] += qty
            reservations[reservation_id] = {"sku": sku, "qty": qty}

            free_after = inventory[sku]["free"]
            reserved_after = inventory[sku]["reserved"]

            applied_indices.append(index)
            emit(
                "M-APP",
                "APP.APPLIED",
                correlation(index),
                level="INFO",
                req=["REQ-0003", "REQ-0005"],
                detail={
                    "index": index,
                    "in_failed": False,
                    "op": "reserve",
                    "sku": sku,
                    "qty": qty,
                    "id": reservation_id,
                    "effect": "free_to_reserved_qty",
                    "exact_transfer": True,
                    "free_before": free_before,
                    "free_after": free_after,
                    "free_delta": free_after - free_before,
                    "reserved_before": reserved_before,
                    "reserved_after": reserved_after,
                    "reserved_delta": reserved_after - reserved_before,
                    "reservation_active": True,
                    "reused_after_cancel": reused_after_cancel,
                },
            )

        elif op == "cancel":
            reservation_id = operation.get("id")
            reservation = reservations.get(reservation_id)

            if reservation is None:
                failed.append(index)
                rejected_indices.append(index)
                emit(
                    "M-APP",
                    "APP.REJECTED",
                    correlation(index),
                    level="WARNING",
                    req=["REQ-0004", "REQ-0005"],
                    detail={
                        "index": index,
                        "in_failed": True,
                        "op": "cancel",
                        "id": reservation_id,
                        "reason": "no_active_reservation",
                        "changed": False,
                    },
                )
                continue

            reserved_sku = reservation["sku"]
            reserved_qty = reservation["qty"]

            free_before = inventory[reserved_sku]["free"]
            reserved_before = inventory[reserved_sku]["reserved"]

            del reservations[reservation_id]
            cancelled_ids.add(reservation_id)
            inventory[reserved_sku]["free"] += reserved_qty
            inventory[reserved_sku]["reserved"] -= reserved_qty

            free_after = inventory[reserved_sku]["free"]
            reserved_after = inventory[reserved_sku]["reserved"]

            applied_indices.append(index)
            emit(
                "M-APP",
                "APP.APPLIED",
                correlation(index),
                level="INFO",
                req=["REQ-0004", "REQ-0005"],
                detail={
                    "index": index,
                    "in_failed": False,
                    "op": "cancel",
                    "id": reservation_id,
                    "sku": reserved_sku,
                    "returned_qty": reserved_qty,
                    "effect": "reserved_to_free_qty",
                    "exact_return": True,
                    "free_before": free_before,
                    "free_after": free_after,
                    "free_delta": free_after - free_before,
                    "reserved_before": reserved_before,
                    "reserved_after": reserved_after,
                    "reserved_delta": reserved_after - reserved_before,
                    "reservation_active": False,
                },
            )

        else:
            failed.append(index)
            rejected_indices.append(index)
            emit(
                "M-APP",
                "APP.REJECTED",
                correlation(index),
                level="WARNING",
                req=["REQ-0005"],
                detail={
                    "index": index,
                    "in_failed": True,
                    "op": op,
                    "reason": "unknown_operation",
                    "changed": False,
                },
            )

    sorted_rejected = sorted(rejected_indices)
    failed_sorted = failed == sorted(failed)
    failed_unique = len(failed) == len(set(failed))
    failed_equals_rejected = failed == sorted_rejected
    failed_excludes_applied = not any(i in applied_indices for i in failed)
    failed_zero_based = all(isinstance(i, int) and i >= 0 for i in failed)

    emit(
        "M-APP",
        "APP.RESULT",
        "c-result",
        level="INFO",
        req=["REQ-0005"],
        detail={
            "failed_count": len(failed),
            "failed": list(failed),
            "failed_equals_rejected": failed_equals_rejected,
            "failed_excludes_applied": failed_excludes_applied,
            "failed_sorted": failed_sorted,
            "failed_unique": failed_unique,
            "failed_zero_based": failed_zero_based,
        },
    )

    result_stock = {
        sku: {
            "free": state["free"],
            "reserved": state["reserved"],
        }
        for sku, state in inventory.items()
    }

    return {"stock": result_stock, "failed": failed}
>>>

<<<FILE scenario.json
[
  {
    "stock": {
      "nut": 5
    },
    "ops": [
      {"op": "out", "sku": "nut", "qty": 5},
      {"op": "in", "sku": "nut", "qty": 4},
      {"op": "reserve", "id": "r1", "sku": "nut", "qty": 3},
      {"op": "cancel", "id": "r1"},
      {"op": "out", "sku": "nut", "qty": 4}
    ]
  },
  {
    "stock": {
      "nut": 5
    },
    "ops": [
      {"op": "reserve", "id": "r0", "sku": "nut", "qty": 3},
      {"op": "out", "sku": "nut", "qty": 3},
      {"op": "out", "sku": "nut", "qty": 2},
      {"op": "reserve", "id": "r0", "sku": "nut", "qty": 1},
      {"op": "reserve", "id": "r2", "sku": "nut", "qty": 1},
      {"op": "reserve", "id": "rg", "sku": "ghost", "qty": 1},
      {"op": "cancel", "id": "missing"},
      {"op": "in", "sku": "apple", "qty": 2},
      {"op": "out", "sku": "ghost", "qty": 1},
      {"op": "cancel", "id": "r0"},
      {"op": "reserve", "id": "r0", "sku": "nut", "qty": 1}
    ]
  }
]
>>>

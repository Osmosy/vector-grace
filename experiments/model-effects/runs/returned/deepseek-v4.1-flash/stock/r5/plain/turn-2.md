<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 5568, "completion_tokens": 10838, "total_tokens": 16406, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 768, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 8181, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0072251, "allowance": 0.00433506, "tokens": {"input": 4800, "output": 10838, "reasoning": 8181, "cache_read": 768, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from src.log import emit


def solve(data: dict) -> dict:
    stock = {}
    for sku, qty in (data.get("stock") or {}).items():
        stock[sku] = {"free": qty, "reserved": 0}

    reserves = {}
    failed = []

    def accounting_ok(sku):
        return stock[sku]["free"] >= 0 and stock[sku]["reserved"] >= 0

    def mark_failed(index, reason):
        failed.append(index)
        emit(
            "M-APP",
            "APP.FAILED.INDEX",
            "c-1",
            level="INFO",
            req=["REQ-0005"],
            detail={
                "index": index,
                "operation_passed": False,
                "out_of_order": False,
            },
        )
        emit(
            "M-APP",
            "APP.OP.FAILED",
            "c-1",
            level="INFO",
            req=["REQ-0005"],
            detail={
                "index": index,
                "listed_in_failed": True,
                "reason": reason,
            },
        )

    ops = data.get("ops") or []

    for i, op in enumerate(ops):
        kind = op.get("op")

        emit(
            "M-APP",
            "APP.OP.RECORDED",
            "c-1",
            level="INFO",
            req=["REQ-0005"],
            detail={
                "index": i,
                "op": kind,
            },
        )

        passed = False

        if kind == "in":
            sku = op["sku"]
            qty = op["qty"]
            created = False

            if sku not in stock:
                stock[sku] = {"free": 0, "reserved": 0}
                created = True
                emit(
                    "M-APP",
                    "APP.SKU.CREATED",
                    "c-1",
                    level="INFO",
                    req=["REQ-0001"],
                    detail={
                        "sku": sku,
                    },
                )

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
                    "sku": sku,
                    "qty": qty,
                    "free_before": free_before,
                    "free_after": free_after,
                    "free_delta": qty,
                    "reserved_delta": 0,
                    "sku_created": created,
                    "accounting_ok": accounting_ok(sku),
                },
            )
            passed = True

        elif kind == "out":
            sku = op["sku"]
            qty = op["qty"]

            if sku not in stock:
                emit(
                    "M-APP",
                    "APP.OUT.REJECTED",
                    "c-1",
                    level="INFO",
                    req=["REQ-0002"],
                    detail={
                        "sku": sku,
                        "qty": qty,
                        "reason": "MISSING_SKU",
                        "sku_existed": False,
                        "changed": False,
                        "free_delta": 0,
                        "reserved_delta": 0,
                    },
                )
                mark_failed(i, "MISSING_SKU")

            elif stock[sku]["free"] < qty:
                emit(
                    "M-APP",
                    "APP.OUT.REJECTED",
                    "c-1",
                    level="INFO",
                    req=["REQ-0002"],
                    detail={
                        "sku": sku,
                        "qty": qty,
                        "reason": "INSUFFICIENT_FREE",
                        "sku_existed": True,
                        "changed": False,
                        "free_delta": 0,
                        "reserved_delta": 0,
                    },
                )
                mark_failed(i, "INSUFFICIENT_FREE")

            else:
                free_before = stock[sku]["free"]
                stock[sku]["free"] -= qty
                free_after = stock[sku]["free"]

                emit(
                    "M-APP",
                    "APP.OUT.APPLIED",
                    "c-1",
                    level="INFO",
                    req=["REQ-0002"],
                    detail={
                        "sku": sku,
                        "qty": qty,
                        "debit_source": "FREE",
                        "sku_existed": True,
                        "free_before": free_before,
                        "free_after": free_after,
                        "free_delta": -qty,
                        "reserved_delta": 0,
                        "accounting_ok": accounting_ok(sku),
                    },
                )
                passed = True

        elif kind == "reserve":
            rid = op["id"]
            sku = op["sku"]
            qty = op["qty"]
            existing = reserves.get(rid)

            if sku not in stock:
                emit(
                    "M-APP",
                    "APP.RESERVE.REJECTED",
                    "c-1",
                    level="INFO",
                    req=["REQ-0003"],
                    detail={
                        "id": rid,
                        "sku": sku,
                        "qty": qty,
                        "reason": "MISSING_SKU",
                        "changed": False,
                        "free_delta": 0,
                        "reserved_delta": 0,
                    },
                )
                mark_failed(i, "MISSING_SKU")

            elif existing is not None and existing.get("active"):
                emit(
                    "M-APP",
                    "APP.RESERVE.REJECTED",
                    "c-1",
                    level="INFO",
                    req=["REQ-0003"],
                    detail={
                        "id": rid,
                        "sku": sku,
                        "qty": qty,
                        "reason": "DUPLICATE_ACTIVE_ID",
                        "existing_reservation_active": True,
                        "changed": False,
                        "free_delta": 0,
                        "reserved_delta": 0,
                    },
                )
                mark_failed(i, "DUPLICATE_ACTIVE_ID")

            elif stock[sku]["free"] < qty:
                emit(
                    "M-APP",
                    "APP.RESERVE.REJECTED",
                    "c-1",
                    level="INFO",
                    req=["REQ-0003"],
                    detail={
                        "id": rid,
                        "sku": sku,
                        "qty": qty,
                        "reason": "INSUFFICIENT_FREE",
                        "changed": False,
                        "free_delta": 0,
                        "reserved_delta": 0,
                    },
                )
                mark_failed(i, "INSUFFICIENT_FREE")

            else:
                stock[sku]["free"] -= qty
                stock[sku]["reserved"] += qty
                reserves[rid] = {
                    "sku": sku,
                    "qty": qty,
                    "active": True,
                }

                emit(
                    "M-APP",
                    "APP.RESERVE.APPLIED",
                    "c-1",
                    level="INFO",
                    req=["REQ-0003"],
                    detail={
                        "id": rid,
                        "sku": sku,
                        "qty": qty,
                        "free_delta": -qty,
                        "reserved_delta": qty,
                        "free_after": stock[sku]["free"],
                        "reservation_active": True,
                        "accounting_ok": accounting_ok(sku),
                    },
                )
                passed = True

        elif kind == "cancel":
            rid = op["id"]
            reservation = reserves.get(rid)

            if reservation is None or not reservation.get("active"):
                emit(
                    "M-APP",
                    "APP.CANCEL.REJECTED",
                    "c-1",
                    level="INFO",
                    req=["REQ-0004"],
                    detail={
                        "id": rid,
                        "reason": "NO_ACTIVE_RESERVATION",
                        "reservation_active": False,
                        "changed": False,
                        "free_delta": 0,
                        "reserved_delta": 0,
                    },
                )
                mark_failed(i, "NO_ACTIVE_RESERVATION")

            else:
                sku = reservation["sku"]
                qty = reservation["qty"]
                stock[sku]["reserved"] -= qty
                stock[sku]["free"] += qty
                reservation["active"] = False

                emit(
                    "M-APP",
                    "APP.CANCEL.APPLIED",
                    "c-1",
                    level="INFO",
                    req=["REQ-0004"],
                    detail={
                        "id": rid,
                        "sku": sku,
                        "qty": qty,
                        "free_delta": qty,
                        "reserved_delta": -qty,
                        "free_after": stock[sku]["free"],
                        "active_before": True,
                        "active_after": False,
                        "accounting_ok": accounting_ok(sku),
                    },
                )
                passed = True

        else:
            mark_failed(i, "UNKNOWN_OP")

        if passed:
            emit(
                "M-APP",
                "APP.OP.PASSED",
                "c-1",
                level="INFO",
                req=["REQ-0005"],
                detail={
                    "index": i,
                    "listed_in_failed": False,
                },
            )

    for sku, state in stock.items():
        emit(
            "M-APP",
            "APP.FINAL.STOCK",
            "c-1",
            level="INFO",
            req=["REQ-0001", "REQ-0002", "REQ-0003", "REQ-0004"],
            detail={
                "sku": sku,
                "present": True,
                "free": state["free"],
                "reserved": state["reserved"],
            },
        )

    failed_sorted = sorted(failed)
    failed_order = "ASCENDING" if failed_sorted == failed else "OTHER"
    failed_unique = len(failed_sorted) == len(set(failed_sorted))

    emit(
        "M-APP",
        "APP.RESULT.SUMMARY",
        "c-1",
        level="INFO",
        req=["REQ-0005"],
        detail={
            "failed_order": failed_order,
            "failed_unique": failed_unique,
        },
    )

    return {
        "stock": {
            sku: {
                "free": state["free"],
                "reserved": state["reserved"],
            }
            for sku, state in stock.items()
        },
        "failed": failed_sorted,
    }
>>>
<<<FILE scenario.json
[
  {
    "stock": {
      "nut": 5
    },
    "ops": [
      {"op": "in", "sku": "nut", "qty": 2},
      {"op": "in", "sku": "bolt", "qty": 3},
      {"op": "out", "sku": "nut", "qty": 7},
      {"op": "out", "sku": "nut", "qty": 1},
      {"op": "out", "sku": "ghost", "qty": 1},
      {"op": "reserve", "id": "r0", "sku": "nut", "qty": 1},
      {"op": "reserve", "id": "r-missing", "sku": "ghost", "qty": 1},
      {"op": "reserve", "id": "r1", "sku": "bolt", "qty": 2},
      {"op": "reserve", "id": "r1", "sku": "bolt", "qty": 1},
      {"op": "cancel", "id": "r1"},
      {"op": "cancel", "id": "r1"}
    ]
  }
]
>>>

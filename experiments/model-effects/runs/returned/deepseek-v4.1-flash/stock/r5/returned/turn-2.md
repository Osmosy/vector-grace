<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 4876, "completion_tokens": 11758, "total_tokens": 16634, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 768, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 8896, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0076733, "allowance": 0.00460398, "tokens": {"input": 4108, "output": 11758, "reasoning": 8896, "cache_read": 768, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from src.log import emit


def compute(data):
    stock_data = data.get("stock", {})
    ops = data.get("ops", [])

    stock = {}
    for sku, qty in stock_data.items():
        stock[sku] = {"free": qty, "reserved": 0}

    active_reservations = {}
    failed = []

    for index, op in enumerate(ops):
        kind = op.get("op")
        sku = op.get("sku")
        qty = op.get("qty")

        if kind == "in":
            if sku not in stock:
                stock[sku] = {"free": 0, "reserved": 0}
            stock[sku]["free"] += qty

        elif kind == "out":
            if sku in stock and stock[sku]["free"] >= qty:
                stock[sku]["free"] -= qty
            else:
                failed.append(index)

        elif kind == "reserve":
            reservation_id = op.get("id")
            if (
                reservation_id not in active_reservations
                and sku in stock
                and stock[sku]["free"] >= qty
            ):
                stock[sku]["free"] -= qty
                stock[sku]["reserved"] += qty
                active_reservations[reservation_id] = {"sku": sku, "qty": qty}
            else:
                failed.append(index)

        elif kind == "cancel":
            reservation_id = op.get("id")
            if reservation_id in active_reservations:
                reservation = active_reservations.pop(reservation_id)
                reserved_sku = reservation["sku"]
                reserved_qty = reservation["qty"]
                stock[reserved_sku]["reserved"] -= reserved_qty
                stock[reserved_sku]["free"] += reserved_qty
            else:
                failed.append(index)

        else:
            failed.append(index)

    return {"stock": stock, "failed": failed}


def prove(data, result):
    stock_data = data.get("stock", {})
    ops = data.get("ops", [])
    result_stock = result.get("stock", {})
    result_failed = result.get("failed", [])

    stock = {}
    for sku, qty in stock_data.items():
        stock[sku] = {"free": qty, "reserved": 0}

    initial_skus = set(stock_data.keys())
    arrived_skus = set(initial_skus)
    active_reservations = {}
    cancelled_ids = set()
    trace_failed = []
    accounted = 0

    for index, op in enumerate(ops):
        kind = op.get("op")
        sku = op.get("sku")
        qty = op.get("qty")
        success = False

        if kind == "in":
            sku_existed = sku in stock
            if not sku_existed:
                stock[sku] = {"free": 0, "reserved": 0}

            free_before = stock[sku]["free"]
            stock[sku]["free"] += qty
            free_after = stock[sku]["free"]
            free_delta = free_after - free_before

            arrived_skus.add(sku)
            success = True

            emit(
                "M-APP",
                "APP.IN_APPLIED",
                "c-1",
                level="INFO",
                req=["REQ-0001"],
                detail={
                    "qty": qty,
                    "free_delta": free_delta,
                    "qty_equals_delta": free_delta == qty,
                    "was_missing": not sku_existed,
                    "created_sku": not sku_existed,
                    "free_after": free_after,
                },
            )

        elif kind == "out":
            sku_exists = sku in stock
            enough_free = sku_exists and stock[sku]["free"] >= qty

            if enough_free:
                free_before = stock[sku]["free"]
                reserved_before = stock[sku]["reserved"]

                stock[sku]["free"] -= qty

                free_after = stock[sku]["free"]
                reserved_after = stock[sku]["reserved"]
                free_delta = free_after - free_before
                reserved_delta = reserved_after - reserved_before

                success = True

                emit(
                    "M-APP",
                    "APP.OUT_APPLIED",
                    "c-1",
                    level="INFO",
                    req=["REQ-0002"],
                    detail={
                        "qty": qty,
                        "free_delta": free_delta,
                        "qty_equals_abs_free_delta": abs(free_delta) == qty,
                        "reserved_delta": reserved_delta,
                        "free_after": free_after,
                        "precondition_ok": True,
                        "free_before_lt_qty": free_before < qty,
                    },
                )
            else:
                reason = "insufficient_free" if sku_exists else "unknown_sku"
                trace_failed.append(index)

                emit(
                    "M-APP",
                    "APP.OUT_REJECTED",
                    "c-1",
                    level="INFO",
                    req=["REQ-0002"],
                    detail={
                        "reason": reason,
                        "state_unchanged": True,
                    },
                )

        elif kind == "reserve":
            reservation_id = op.get("id")
            id_was_active = reservation_id in active_reservations
            sku_exists = sku in stock
            enough_free = sku_exists and stock[sku]["free"] >= qty

            if (not id_was_active) and sku_exists and enough_free:
                free_before = stock[sku]["free"]
                reserved_before = stock[sku]["reserved"]

                stock[sku]["free"] -= qty
                stock[sku]["reserved"] += qty
                active_reservations[reservation_id] = {"sku": sku, "qty": qty}

                free_after = stock[sku]["free"]
                reserved_after = stock[sku]["reserved"]
                free_delta = free_after - free_before
                reserved_delta = reserved_after - reserved_before
                reused_cancelled_id = reservation_id in cancelled_ids

                success = True

                emit(
                    "M-APP",
                    "APP.RESERVE_APPLIED",
                    "c-1",
                    level="INFO",
                    req=["REQ-0003"],
                    detail={
                        "qty": qty,
                        "free_delta": free_delta,
                        "reserved_delta": reserved_delta,
                        "qty_moved": free_delta == -qty and reserved_delta == qty,
                        "free_after": free_after,
                        "reserved_after": reserved_after,
                        "precondition_ok": True,
                        "id_was_active_before": False,
                        "reused_cancelled_id": reused_cancelled_id,
                    },
                )
            else:
                if id_was_active:
                    reason = "duplicate_active_id"
                elif not sku_exists:
                    reason = "unknown_sku"
                else:
                    reason = "insufficient_free"

                trace_failed.append(index)

                emit(
                    "M-APP",
                    "APP.RESERVE_REJECTED",
                    "c-1",
                    level="INFO",
                    req=["REQ-0003"],
                    detail={
                        "reason": reason,
                        "state_unchanged": True,
                        "id_was_active": id_was_active,
                    },
                )

        elif kind == "cancel":
            reservation_id = op.get("id")

            if reservation_id in active_reservations:
                reservation = active_reservations.pop(reservation_id)
                reserved_sku = reservation["sku"]
                reserved_qty = reservation["qty"]

                free_before = stock[reserved_sku]["free"]
                reserved_before = stock[reserved_sku]["reserved"]

                stock[reserved_sku]["reserved"] -= reserved_qty
                stock[reserved_sku]["free"] += reserved_qty

                free_after = stock[reserved_sku]["free"]
                reserved_after = stock[reserved_sku]["reserved"]
                free_delta = free_after - free_before
                reserved_delta = reserved_after - reserved_before

                cancelled_ids.add(reservation_id)
                success = True

                emit(
                    "M-APP",
                    "APP.CANCEL_APPLIED",
                    "c-1",
                    level="INFO",
                    req=["REQ-0004"],
                    detail={
                        "qty": reserved_qty,
                        "free_delta": free_delta,
                        "reserved_delta": reserved_delta,
                        "qty_returned": (
                            free_delta == reserved_qty
                            and reserved_delta == -reserved_qty
                        ),
                        "free_after": free_after,
                        "reserved_after": reserved_after,
                        "reservation_active_before": True,
                        "precondition_ok": True,
                    },
                )
            else:
                trace_failed.append(index)

                emit(
                    "M-APP",
                    "APP.CANCEL_REJECTED",
                    "c-1",
                    level="INFO",
                    req=["REQ-0004"],
                    detail={
                        "reason": "no_active_reservation",
                        "state_unchanged": True,
                    },
                )

        else:
            trace_failed.append(index)

        accounted += 1
        emit(
            "M-APP",
            "APP.OP_RESULT",
            "c-1",
            level="INFO",
            req=["REQ-0005"],
            detail={
                "index": index,
                "outcome": "success" if success else "failure",
                "listed_in_failed": index in result_failed,
            },
        )

    failed_matches_outcomes = result_failed == trace_failed
    zero_based = failed_matches_outcomes and all(
        isinstance(value, int) and 0 <= value < len(ops)
        for value in result_failed
    )
    all_ops_accounted = accounted == len(ops)
    failed_sorted_ascending = result_failed == sorted(result_failed)
    failed_unique = len(result_failed) == len(set(result_failed))
    all_arrived_skus_present = all(sku in result_stock for sku in arrived_skus)
    result_stock_matches = result_stock == stock

    emit(
        "M-APP",
        "APP.RESULT_EMITTED",
        "c-1",
        level="INFO",
        req=["REQ-0001", "REQ-0005"],
        detail={
            "all_arrived_skus_present": all_arrived_skus_present,
            "zero_based": zero_based,
            "all_ops_accounted": all_ops_accounted,
            "failed_sorted_ascending": failed_sorted_ascending,
            "failed_unique": failed_unique,
            "failed_matches_outcomes": failed_matches_outcomes,
            "result_stock_matches": result_stock_matches,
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
      "nut": 5
    },
    "ops": [
      {
        "op": "in",
        "sku": "nut",
        "qty": 2
      },
      {
        "op": "in",
        "sku": "bolt",
        "qty": 4
      },
      {
        "op": "out",
        "sku": "ghost",
        "qty": 1
      },
      {
        "op": "out",
        "sku": "nut",
        "qty": 100
      },
      {
        "op": "out",
        "sku": "bolt",
        "qty": 4
      },
      {
        "op": "reserve",
        "id": "r_over",
        "sku": "nut",
        "qty": 100
      },
      {
        "op": "reserve",
        "id": "r_unknown",
        "sku": "ghost",
        "qty": 1
      },
      {
        "op": "reserve",
        "id": "r1",
        "sku": "nut",
        "qty": 3
      },
      {
        "op": "reserve",
        "id": "r1",
        "sku": "nut",
        "qty": 1
      },
      {
        "op": "cancel",
        "id": "r1"
      },
      {
        "op": "reserve",
        "id": "r1",
        "sku": "nut",
        "qty": 2
      },
      {
        "op": "cancel",
        "id": "nope"
      }
    ]
  }
]
>>>

<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 5553, "completion_tokens": 12582, "total_tokens": 18135, "prompt_tokens_details": {"cached_tokens": 768}, "completion_tokens_details": {"reasoning_tokens": 9407}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.01653851, "allowance": 0.0099231, "tokens": {"input": 4785, "output": 12582, "reasoning": 9407, "cache_read": 768, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from src.log import emit


def compute(data):
    ops = data.get("ops", [])
    initial = data.get("stock", {})

    state = {}
    for sku, qty in initial.items():
        state[sku] = {"free": qty, "reserved": 0}

    active = {}
    failed = []

    for index, op in enumerate(ops):
        kind = op.get("op")

        if kind == "in":
            sku = op["sku"]
            qty = op["qty"]
            if sku not in state:
                state[sku] = {"free": 0, "reserved": 0}
            state[sku]["free"] += qty

        elif kind == "out":
            sku = op["sku"]
            qty = op["qty"]
            if sku not in state or state[sku]["free"] < qty:
                failed.append(index)
            else:
                state[sku]["free"] -= qty

        elif kind == "reserve":
            res_id = op["id"]
            sku = op["sku"]
            qty = op["qty"]
            if res_id in active or sku not in state or state[sku]["free"] < qty:
                failed.append(index)
            else:
                state[sku]["free"] -= qty
                state[sku]["reserved"] += qty
                active[res_id] = (sku, qty)

        elif kind == "cancel":
            res_id = op["id"]
            if res_id not in active:
                failed.append(index)
            else:
                sku, qty = active.pop(res_id)
                state[sku]["free"] += qty
                state[sku]["reserved"] -= qty

        else:
            failed.append(index)

    return {"stock": state, "failed": failed}


def prove(data, result):
    ops = data.get("ops", [])
    initial = data.get("stock", {})
    result_stock = result.get("stock", {})
    failed = list(result.get("failed", []))
    failed_set = set(failed)

    state = {}
    for sku, qty in initial.items():
        state[sku] = {"free": qty, "reserved": 0}

    active = {}
    result_indexes = []
    record_failed_indexes = []

    for index, op in enumerate(ops):
        kind = op.get("op")
        listed = index in failed_set
        success = not listed
        result_indexes.append(index)

        if success:
            if kind == "in":
                sku = op["sku"]
                qty = op["qty"]
                existed = sku in state
                free_before = state[sku]["free"] if existed else 0
                if not existed:
                    state[sku] = {"free": 0, "reserved": 0}
                state[sku]["free"] += qty
                free_after = state[sku]["free"]
                free_delta = free_after - free_before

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
                        "free_before": free_before,
                        "free_after": free_after,
                        "free_delta": free_delta,
                        "delta_matches_qty": free_delta == qty,
                        "sku_existed_before": existed,
                        "created_sku": not existed,
                    },
                )

            elif kind == "out":
                sku = op["sku"]
                qty = op["qty"]
                free_before = state[sku]["free"]
                reserved_before = state[sku]["reserved"]
                state[sku]["free"] -= qty
                free_after = state[sku]["free"]
                reserved_after = state[sku]["reserved"]
                free_delta = free_after - free_before
                reserved_delta = reserved_after - reserved_before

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
                        "free_delta": free_delta,
                        "reserved_delta": reserved_delta,
                        "delta_matches_negative_qty": free_delta == -qty,
                    },
                )

            elif kind == "reserve":
                res_id = op["id"]
                sku = op["sku"]
                qty = op["qty"]
                was_duplicate = res_id in active
                free_before = state[sku]["free"]
                reserved_before = state[sku]["reserved"]

                state[sku]["free"] -= qty
                state[sku]["reserved"] += qty
                active[res_id] = (sku, qty)

                free_after = state[sku]["free"]
                reserved_after = state[sku]["reserved"]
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
                        "id": res_id,
                        "sku": sku,
                        "qty": qty,
                        "free_before": free_before,
                        "free_after": free_after,
                        "reserved_before": reserved_before,
                        "reserved_after": reserved_after,
                        "free_delta": free_delta,
                        "reserved_delta": reserved_delta,
                        "free_delta_matches_negative_qty": free_delta == -qty,
                        "reserved_delta_matches_qty": reserved_delta == qty,
                        "active_id_was_duplicate": was_duplicate,
                    },
                )

            elif kind == "cancel":
                res_id = op["id"]
                sku, qty = active.pop(res_id)
                free_before = state[sku]["free"]
                reserved_before = state[sku]["reserved"]

                state[sku]["free"] += qty
                state[sku]["reserved"] -= qty

                free_after = state[sku]["free"]
                reserved_after = state[sku]["reserved"]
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
                        "id": res_id,
                        "sku": sku,
                        "qty": qty,
                        "free_before": free_before,
                        "free_after": free_after,
                        "reserved_before": reserved_before,
                        "reserved_after": reserved_after,
                        "free_delta": free_delta,
                        "reserved_delta": reserved_delta,
                        "free_delta_matches_qty": free_delta == qty,
                        "reserved_delta_matches_negative_qty": reserved_delta == -qty,
                        "active_reservation_found": True,
                        "reservation_removed": res_id not in active,
                    },
                )

            else:
                emit(
                    "M-APP",
                    "APP.OP.FAILED",
                    "c-1",
                    level="INFO",
                    req=[],
                    detail={
                        "index": index,
                        "op": kind,
                        "reason": "unsupported_op",
                        "state_changed": False,
                    },
                )
                success = False
                listed = False

        else:
            record_failed_indexes.append(index)

            if kind == "out":
                sku = op["sku"]
                qty = op["qty"]
                if sku not in state:
                    reason = "missing_sku"
                elif state[sku]["free"] < qty:
                    reason = "insufficient_free"
                else:
                    reason = "unknown_failure"
                reqs = ["REQ-0002"]

            elif kind == "reserve":
                res_id = op["id"]
                sku = op["sku"]
                qty = op["qty"]
                if res_id in active:
                    reason = "duplicate_active_id"
                elif sku not in state:
                    reason = "missing_sku"
                elif state[sku]["free"] < qty:
                    reason = "insufficient_free"
                else:
                    reason = "unknown_failure"
                reqs = ["REQ-0003"]

            elif kind == "cancel":
                res_id = op["id"]
                if res_id not in active:
                    reason = "no_active_reservation"
                else:
                    reason = "unknown_failure"
                reqs = ["REQ-0004"]

            elif kind == "in":
                reason = "unexpected_in_failure"
                reqs = ["REQ-0001"]

            else:
                reason = "unsupported_op"
                reqs = []

            failed_detail = {
                "index": index,
                "op": kind,
                "reason": reason,
                "state_changed": False,
            }
            if "sku" in op:
                failed_detail["sku"] = op["sku"]
            if "id" in op:
                failed_detail["id"] = op["id"]

            emit(
                "M-APP",
                "APP.OP.FAILED",
                "c-1",
                level="INFO",
                req=reqs,
                detail=failed_detail,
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
                "success": success,
                "listed_in_failed": listed,
            },
        )

    initial_skus = set(initial.keys())
    incoming_skus = set()
    for op in ops:
        if op.get("op") == "in" and "sku" in op:
            incoming_skus.add(op["sku"])

    known_skus = initial_skus | incoming_skus

    for sku in sorted(known_skus):
        was_initial = sku in initial_skus
        was_incoming = sku in incoming_skus
        if was_initial and was_incoming:
            origin = "initial_and_incoming"
        elif was_initial:
            origin = "initial"
        else:
            origin = "incoming"

        emit(
            "M-APP",
            "APP.STOCK.OUTPUT",
            "c-1",
            level="INFO",
            req=["REQ-0001"],
            detail={
                "sku": sku,
                "present": sku in result_stock,
                "origin": origin,
                "final_entry": result_stock.get(sku),
            },
        )

    failed_unique = len(failed) == len(set(failed))
    failed_sorted_ascending = failed == sorted(failed)
    failed_matches_results = record_failed_indexes == failed
    result_count_matches_ops = len(result_indexes) == len(ops)
    result_indexes_unique = len(result_indexes) == len(set(result_indexes))
    indexes_are_zero_based_positions = result_indexes == list(range(len(ops)))
    all_known_skus_in_output = all(sku in result_stock for sku in known_skus)

    emit(
        "M-APP",
        "APP.FINAL.SUMMARY",
        "c-1",
        level="INFO",
        req=["REQ-0001", "REQ-0005"],
        detail={
            "all_known_skus_in_output": all_known_skus_in_output,
            "failed_unique": failed_unique,
            "failed_sorted_ascending": failed_sorted_ascending,
            "failed_matches_results": failed_matches_results,
            "result_count_matches_ops": result_count_matches_ops,
            "result_indexes_unique": result_indexes_unique,
            "indexes_are_zero_based_positions": indexes_are_zero_based_positions,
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
      {
        "op": "in",
        "sku": "nut",
        "qty": 2
      },
      {
        "op": "in",
        "sku": "washer",
        "qty": 4
      },
      {
        "op": "out",
        "sku": "nut",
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
        "op": "reserve",
        "id": "r2",
        "sku": "nut",
        "qty": 5
      },
      {
        "op": "reserve",
        "id": "r3",
        "sku": "ghost",
        "qty": 1
      },
      {
        "op": "cancel",
        "id": "r1"
      },
      {
        "op": "cancel",
        "id": "r1"
      },
      {
        "op": "out",
        "sku": "bolt",
        "qty": 1
      },
      {
        "op": "out",
        "sku": "bolt",
        "qty": 1
      },
      {
        "op": "out",
        "sku": "ghost",
        "qty": 1
      }
    ]
  }
]
>>>

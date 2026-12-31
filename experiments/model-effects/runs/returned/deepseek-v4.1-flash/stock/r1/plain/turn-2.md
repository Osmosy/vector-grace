<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 6035, "completion_tokens": 10398, "total_tokens": 16433, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 768, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 7364, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.01406231, "allowance": 0.00843738, "tokens": {"input": 5267, "output": 10398, "reasoning": 7364, "cache_read": 768, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from src.log import emit


def _stock_shape_valid(stock_out: dict) -> bool:
    for value in stock_out.values():
        if not isinstance(value, dict):
            return False
        if set(value.keys()) != {"free", "reserved"}:
            return False
        free = value["free"]
        reserved = value["reserved"]
        if type(free) is not int or type(reserved) is not int:
            return False
        if free < 0 or reserved < 0:
            return False
    return True


def solve(data: dict) -> dict:
    initial_stock = data.get("stock", {}) or {}
    ops = data.get("ops", []) or []

    stock = {}
    for sku, qty in initial_stock.items():
        stock[sku] = {"free": qty, "reserved": 0}

    expected_skus = set(stock.keys())
    reservations = {}
    failed = []
    result_indices = []
    result_oks = []

    for index, operation in enumerate(ops):
        kind = operation.get("op")
        ok = True
        detail = {}

        if kind == "in":
            sku = operation.get("sku")
            qty = operation.get("qty")
            sku_exists = sku in stock

            if not sku_exists:
                stock[sku] = {"free": 0, "reserved": 0}
            expected_skus.add(sku)

            free_before = stock[sku]["free"]
            reserved_before = stock[sku]["reserved"]
            stock[sku]["free"] += qty
            free_delta = qty
            reserved_delta = 0

            detail = {
                "sku": sku,
                "qty": qty,
                "sku_exists": sku_exists,
                "sku_created": not sku_exists,
                "free_delta": free_delta,
                "reserved_delta": reserved_delta,
                "deltas_match_qty": free_delta == qty and reserved_delta == 0,
                "free_after": stock[sku]["free"],
                "reserved_after": stock[sku]["reserved"],
                "stock_changed": True,
            }
            req = ["REQ-0001", "REQ-0005"]

        elif kind == "out":
            sku = operation.get("sku")
            qty = operation.get("qty")
            sku_exists = sku in stock

            if not sku_exists:
                ok = False
                detail = {
                    "sku": sku,
                    "qty": qty,
                    "sku_exists": False,
                    "had_enough_free": False,
                    "reason": "sku_not_found",
                    "free_delta": 0,
                    "reserved_delta": 0,
                    "deltas_match_qty": False,
                    "stock_changed": False,
                }
            else:
                free_before = stock[sku]["free"]
                reserved_before = stock[sku]["reserved"]
                had_enough_free = free_before >= qty

                if not had_enough_free:
                    ok = False
                    detail = {
                        "sku": sku,
                        "qty": qty,
                        "sku_exists": True,
                        "had_enough_free": False,
                        "reason": "insufficient_free",
                        "free_delta": 0,
                        "reserved_delta": 0,
                        "deltas_match_qty": False,
                        "free_after": free_before,
                        "reserved_after": reserved_before,
                        "stock_changed": False,
                    }
                else:
                    stock[sku]["free"] -= qty
                    free_delta = -qty
                    reserved_delta = 0
                    detail = {
                        "sku": sku,
                        "qty": qty,
                        "sku_exists": True,
                        "had_enough_free": True,
                        "free_delta": free_delta,
                        "reserved_delta": reserved_delta,
                        "deltas_match_qty": free_delta == -qty and reserved_delta == 0,
                        "free_after": stock[sku]["free"],
                        "reserved_after": stock[sku]["reserved"],
                        "stock_changed": True,
                    }
            req = ["REQ-0002", "REQ-0005"]

        elif kind == "reserve":
            reservation_id = operation.get("id")
            sku = operation.get("sku")
            qty = operation.get("qty")
            id_active_before = reservation_id in reservations
            sku_exists = sku in stock

            if id_active_before:
                ok = False
                detail = {
                    "id": reservation_id,
                    "sku": sku,
                    "qty": qty,
                    "sku_exists": sku_exists,
                    "id_active_before": True,
                    "id_active_after": True,
                    "reason": "duplicate_active_reservation",
                    "free_delta": 0,
                    "reserved_delta": 0,
                    "deltas_match_qty": False,
                    "stock_changed": False,
                }
            elif not sku_exists:
                ok = False
                detail = {
                    "id": reservation_id,
                    "sku": sku,
                    "qty": qty,
                    "sku_exists": False,
                    "had_enough_free": False,
                    "id_active_before": False,
                    "id_active_after": False,
                    "reason": "sku_not_found",
                    "free_delta": 0,
                    "reserved_delta": 0,
                    "deltas_match_qty": False,
                    "stock_changed": False,
                }
            else:
                free_before = stock[sku]["free"]
                reserved_before = stock[sku]["reserved"]
                had_enough_free = free_before >= qty

                if not had_enough_free:
                    ok = False
                    detail = {
                        "id": reservation_id,
                        "sku": sku,
                        "qty": qty,
                        "sku_exists": True,
                        "had_enough_free": False,
                        "id_active_before": False,
                        "id_active_after": False,
                        "reason": "insufficient_free",
                        "free_delta": 0,
                        "reserved_delta": 0,
                        "deltas_match_qty": False,
                        "free_after": free_before,
                        "reserved_after": reserved_before,
                        "stock_changed": False,
                    }
                else:
                    stock[sku]["free"] -= qty
                    stock[sku]["reserved"] += qty
                    reservations[reservation_id] = {"sku": sku, "qty": qty}
                    free_delta = -qty
                    reserved_delta = qty
                    detail = {
                        "id": reservation_id,
                        "sku": sku,
                        "qty": qty,
                        "sku_exists": True,
                        "had_enough_free": True,
                        "id_active_before": False,
                        "id_active_after": True,
                        "free_delta": free_delta,
                        "reserved_delta": reserved_delta,
                        "deltas_match_qty": free_delta == -qty and reserved_delta == qty,
                        "free_after": stock[sku]["free"],
                        "reserved_after": stock[sku]["reserved"],
                        "stock_changed": True,
                    }
            req = ["REQ-0003", "REQ-0005"]

        elif kind == "cancel":
            reservation_id = operation.get("id")
            id_active_before = reservation_id in reservations

            if not id_active_before:
                ok = False
                detail = {
                    "id": reservation_id,
                    "id_active_before": False,
                    "id_active_after": False,
                    "reason": "no_active_reservation",
                    "free_delta": 0,
                    "reserved_delta": 0,
                    "deltas_match_qty": False,
                    "stock_changed": False,
                }
            else:
                reservation = reservations.pop(reservation_id)
                sku = reservation["sku"]
                qty = reservation["qty"]
                stock[sku]["free"] += qty
                stock[sku]["reserved"] -= qty
                free_delta = qty
                reserved_delta = -qty
                detail = {
                    "id": reservation_id,
                    "sku": sku,
                    "qty": qty,
                    "sku_exists": True,
                    "id_active_before": True,
                    "id_active_after": False,
                    "free_delta": free_delta,
                    "reserved_delta": reserved_delta,
                    "deltas_match_qty": free_delta == qty and reserved_delta == -qty,
                    "free_after": stock[sku]["free"],
                    "reserved_after": stock[sku]["reserved"],
                    "stock_changed": True,
                }
            req = ["REQ-0004", "REQ-0005"]

        else:
            ok = False
            detail = {
                "reason": "unsupported_operation",
                "free_delta": 0,
                "reserved_delta": 0,
                "deltas_match_qty": False,
                "stock_changed": False,
            }
            req = ["REQ-0005"]

        if not ok:
            failed.append(index)

        result_indices.append(index)
        result_oks.append(ok)

        emit(
            "M-APP",
            "APP.OP_RESULT",
            "c-1",
            level="INFO",
            req=req,
            detail={
                "index": index,
                "op": kind,
                "ok": ok,
                "in_failed": not ok,
                **detail,
            },
        )

    output = {
        "stock": {
            sku: {
                "free": state["free"],
                "reserved": state["reserved"],
            }
            for sku, state in stock.items()
        },
        "failed": list(failed),
    }

    failed_from_results = [
        result_indices[pos]
        for pos, was_ok in enumerate(result_oks)
        if not was_ok
    ]

    summary = {
        "stock_preserves_seen_skus": set(stock.keys()) == expected_skus,
        "output_stock_shape_valid": _stock_shape_valid(output["stock"]),
        "results_count_matches_ops": len(result_indices) == len(ops),
        "indices_match_input_positions": result_indices == list(range(len(ops))),
        "failed_membership_complete": set(failed) == set(failed_from_results),
        "failed_list_matches_results": failed == failed_from_results,
        "failed_list_matches_output": failed == output["failed"],
        "failed_indices_unique": len(failed) == len(set(failed)),
        "failed_indices_nonnegative": all(i >= 0 for i in failed),
        "failed_indices_strictly_ascending": all(
            failed[i] < failed[i + 1] for i in range(len(failed) - 1)
        ),
    }

    emit(
        "M-APP",
        "APP.RUN_SUMMARY",
        "c-1",
        level="INFO",
        req=[
            "REQ-0001",
            "REQ-0002",
            "REQ-0003",
            "REQ-0004",
            "REQ-0005",
        ],
        detail=summary,
    )

    return output
>>>
<<<FILE scenario.json
[
  {
    "stock": {
      "nut": 5,
      "bolt": 10
    },
    "ops": [
      {
        "op": "in",
        "sku": "nut",
        "qty": 2
      },
      {
        "op": "in",
        "sku": "screw",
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
        "op": "cancel",
        "id": "r1"
      },
      {
        "op": "cancel",
        "id": "r1"
      }
    ]
  },
  {
    "stock": {
      "bolt": 1
    },
    "ops": [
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
  },
  {
    "stock": {
      "nut": 1
    },
    "ops": [
      {
        "op": "reserve",
        "id": "r2",
        "sku": "nut",
        "qty": 2
      },
      {
        "op": "reserve",
        "id": "r3",
        "sku": "ghost",
        "qty": 1
      },
      {
        "op": "reserve",
        "id": "r4",
        "sku": "nut",
        "qty": 1
      },
      {
        "op": "cancel",
        "id": "r4"
      }
    ]
  }
]
>>>

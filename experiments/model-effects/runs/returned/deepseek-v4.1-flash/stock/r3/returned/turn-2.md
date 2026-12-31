<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 5690, "completion_tokens": 11777, "total_tokens": 17467, "prompt_tokens_details": {"cached_tokens": 512}, "completion_tokens_details": {"reasoning_tokens": 8840}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00784444, "allowance": 0.00470666, "tokens": {"input": 5178, "output": 11777, "reasoning": 8840, "cache_read": 512, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from src.log import emit


def compute(data: dict) -> dict:
    stock_in = data.get("stock", {})
    state = {sku: [int(qty), 0] for sku, qty in stock_in.items()}
    active = {}
    failed = []

    for index, op in enumerate(data.get("ops", [])):
        kind = op.get("op")

        if kind == "in":
            sku = op["sku"]
            qty = int(op["qty"])
            if sku not in state:
                state[sku] = [0, 0]
            state[sku][0] += qty

        elif kind == "out":
            sku = op["sku"]
            qty = int(op["qty"])
            if sku in state and state[sku][0] >= qty:
                state[sku][0] -= qty
            else:
                failed.append(index)

        elif kind == "reserve":
            reservation_id = op["id"]
            sku = op["sku"]
            qty = int(op["qty"])
            if (
                reservation_id not in active
                and sku in state
                and state[sku][0] >= qty
            ):
                state[sku][0] -= qty
                state[sku][1] += qty
                active[reservation_id] = (sku, qty)
            else:
                failed.append(index)

        elif kind == "cancel":
            reservation_id = op["id"]
            if reservation_id in active:
                sku, qty = active.pop(reservation_id)
                state[sku][0] += qty
                state[sku][1] -= qty
            else:
                failed.append(index)

    result_stock = {
        sku: {"free": values[0], "reserved": values[1]}
        for sku, values in state.items()
    }
    return {"stock": result_stock, "failed": failed}


def prove(data: dict, result: dict) -> None:
    ops = data.get("ops", [])
    result_failed = list(result.get("failed", []))
    failed_set = set(result_failed)

    state = {
        sku: [int(qty), 0]
        for sku, qty in data.get("stock", {}).items()
    }
    active = {}
    logged_count = 0

    for index, op in enumerate(ops):
        kind = op.get("op")
        reservation_id = op.get("id") if kind in ("reserve", "cancel") else None
        reservation_active_before = (
            reservation_id in active
            if kind in ("reserve", "cancel")
            else False
        )

        sku = op.get("sku")
        qty = int(op.get("qty", 0))

        if kind == "cancel":
            if reservation_active_before:
                sku, qty = active[reservation_id]
            else:
                sku = None
                qty = 0

        sku_existed = sku in state if sku is not None else False
        free_before = state[sku][0] if sku_existed else 0
        reserved_before = state[sku][1] if sku_existed else 0

        sufficient_free = False
        qty_equals_free = False
        if kind in ("out", "reserve"):
            sufficient_free = sku_existed and free_before >= qty
            qty_equals_free = sku_existed and free_before == qty

        outcome = "failed" if index in failed_set else "applied"
        sku_created = False

        if outcome == "applied":
            if kind == "in":
                if sku not in state:
                    state[sku] = [0, 0]
                    sku_created = True
                state[sku][0] += qty

            elif kind == "out":
                if sku in state:
                    state[sku][0] -= qty

            elif kind == "reserve":
                if reservation_id not in active:
                    if sku not in state:
                        state[sku] = [0, 0]
                    state[sku][0] -= qty
                    state[sku][1] += qty
                    active[reservation_id] = (sku, qty)

            elif kind == "cancel":
                if reservation_active_before:
                    state[sku][0] += qty
                    state[sku][1] -= qty
                    active.pop(reservation_id)

        sku_exists_after = sku in state if sku is not None else False
        free_after = state[sku][0] if sku_exists_after else 0
        reserved_after = state[sku][1] if sku_exists_after else 0
        free_delta = free_after - free_before
        reserved_delta = reserved_after - reserved_before

        changed = free_delta != 0 or reserved_delta != 0

        if outcome == "applied":
            if kind in ("in", "out"):
                qty_balanced = (
                    abs(free_delta) == qty
                    and reserved_delta == 0
                )
            elif kind in ("reserve", "cancel"):
                qty_balanced = (
                    abs(free_delta) == qty
                    and abs(reserved_delta) == qty
                )
            else:
                qty_balanced = False
        else:
            qty_balanced = False

        reservation_closed = (
            kind == "cancel"
            and outcome == "applied"
            and reservation_active_before
        )

        detail = {
            "index": index,
            "op": kind,
            "outcome": outcome,
            "sku": sku,
            "qty": qty,
            "sku_existed": sku_existed,
            "sku_created": sku_created,
            "sufficient_free": sufficient_free,
            "qty_equals_free": qty_equals_free,
            "reservation_active_before": reservation_active_before,
            "reservation_closed": reservation_closed,
            "free_delta": free_delta,
            "reserved_delta": reserved_delta,
            "free_after": free_after,
            "reserved_after": reserved_after,
            "changed": changed,
            "qty_balanced": qty_balanced,
        }

        req_map = {
            "in": ["REQ-0001", "REQ-0005"],
            "out": ["REQ-0002", "REQ-0005"],
            "reserve": ["REQ-0003", "REQ-0005"],
            "cancel": ["REQ-0004", "REQ-0005"],
        }
        emit(
            "M-APP",
            "APP.OP",
            "c-1",
            level="INFO",
            req=req_map.get(kind, ["REQ-0005"]),
            detail=detail,
        )
        logged_count += 1

    expected_state = {
        sku: [int(qty), 0]
        for sku, qty in data.get("stock", {}).items()
    }
    expected_active = {}
    expected_failed = []

    for index, op in enumerate(ops):
        kind = op.get("op")

        if kind == "in":
            sku = op["sku"]
            qty = int(op["qty"])
            if sku not in expected_state:
                expected_state[sku] = [0, 0]
            expected_state[sku][0] += qty

        elif kind == "out":
            sku = op["sku"]
            qty = int(op["qty"])
            if sku in expected_state and expected_state[sku][0] >= qty:
                expected_state[sku][0] -= qty
            else:
                expected_failed.append(index)

        elif kind == "reserve":
            reservation_id = op["id"]
            sku = op["sku"]
            qty = int(op["qty"])
            if (
                reservation_id not in expected_active
                and sku in expected_state
                and expected_state[sku][0] >= qty
            ):
                expected_state[sku][0] -= qty
                expected_state[sku][1] += qty
                expected_active[reservation_id] = (sku, qty)
            else:
                expected_failed.append(index)

        elif kind == "cancel":
            reservation_id = op["id"]
            if reservation_id in expected_active:
                sku, qty = expected_active.pop(reservation_id)
                expected_state[sku][0] += qty
                expected_state[sku][1] -= qty
            else:
                expected_failed.append(index)

    expected_stock = {
        sku: {"free": values[0], "reserved": values[1]}
        for sku, values in expected_state.items()
    }

    expected_failed_set = set(expected_failed)
    expected_applied_set = {
        index for index in range(len(ops))
        if index not in expected_failed_set
    }
    result_failed_set = set(result_failed)

    all_ops_logged = logged_count == len(ops)
    index_base = 0
    failed_sorted = result_failed == sorted(result_failed)
    failed_unique = len(result_failed) == len(result_failed_set)
    failed_matches_output = result_failed_set == expected_failed_set
    all_failed_ops_listed = all(
        index in result_failed_set for index in expected_failed
    )
    failed_excludes_applied = all(
        index not in expected_applied_set for index in result_failed_set
    )
    stock_matches = result.get("stock") == expected_stock

    emit(
        "M-APP",
        "APP.RESULT",
        "c-1",
        level="INFO",
        req=[
            "REQ-0001",
            "REQ-0002",
            "REQ-0003",
            "REQ-0004",
            "REQ-0005",
        ],
        detail={
            "all_ops_logged": all_ops_logged,
            "index_base": index_base,
            "failed_sorted": failed_sorted,
            "failed_unique": failed_unique,
            "failed_matches_output": failed_matches_output,
            "all_failed_ops_listed": all_failed_ops_listed,
            "failed_excludes_applied": failed_excludes_applied,
            "stock_matches": stock_matches,
        },
    )


def solve(data: dict) -> dict:
    result = compute(data)
    prove(data, result)
    return result
>>>
<<<FILE scenario.json
[
  {
    "stock": {"nut": 5},
    "ops": [
      {"op": "in", "sku": "nut", "qty": 2},
      {"op": "out", "sku": "nut", "qty": 1},
      {"op": "reserve", "id": "r1", "sku": "nut", "qty": 3},
      {"op": "reserve", "id": "r1", "sku": "nut", "qty": 2},
      {"op": "cancel", "id": "r1"},
      {"op": "reserve", "id": "r1", "sku": "nut", "qty": 6},
      {"op": "reserve", "id": "r2", "sku": "nut", "qty": 1},
      {"op": "cancel", "id": "r2"},
      {"op": "out", "sku": "nut", "qty": 1},
      {"op": "in", "sku": "nut", "qty": 1},
      {"op": "cancel", "id": "r1"}
    ]
  },
  {
    "stock": {"pen": 2},
    "ops": [
      {"op": "in", "sku": "pencil", "qty": 5},
      {"op": "out", "sku": "pencil", "qty": 5},
      {"op": "out", "sku": "pencil", "qty": 1},
      {"op": "out", "sku": "unknown", "qty": 1},
      {"op": "reserve", "id": "rp", "sku": "pencil", "qty": 1},
      {"op": "reserve", "id": "rn", "sku": "unknown", "qty": 1},
      {"op": "cancel", "id": "rp"}
    ]
  },
  {
    "stock": {"bolt": 10},
    "ops": [
      {"op": "reserve", "id": "r1", "sku": "bolt", "qty": 3},
      {"op": "reserve", "id": "r1", "sku": "bolt", "qty": 2},
      {"op": "reserve", "id": "r2", "sku": "bolt", "qty": 8},
      {"op": "cancel", "id": "r1"},
      {"op": "reserve", "id": "r1", "sku": "bolt", "qty": 10},
      {"op": "cancel", "id": "r1"}
    ]
  }
]
>>>

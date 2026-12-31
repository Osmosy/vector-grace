# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи stock</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes>APP.OP.CANCEL.FAIL APP.OP.CANCEL.OK APP.OP.IN APP.OP.OUT.FAIL APP.OP.OUT.OK APP.OP.RESERVE.FAIL APP.OP.RESERVE.OK APP.OP.RESULT APP.OUTPUT</log-codes>
# </module-contract>
from src.log import emit


def compute(data):
    stock = {}
    for sku, qty in data.get("stock", {}).items():
        stock[sku] = {"free": qty, "reserved": 0}

    active = {}
    failed = []

    for index, op in enumerate(data.get("ops", [])):
        kind = op.get("op")

        if kind == "in":
            sku = op["sku"]
            qty = op["qty"]
            if sku not in stock:
                stock[sku] = {"free": 0, "reserved": 0}
            stock[sku]["free"] += qty

        elif kind == "out":
            sku = op["sku"]
            qty = op["qty"]
            if sku not in stock or stock[sku]["free"] < qty:
                failed.append(index)
            else:
                stock[sku]["free"] -= qty

        elif kind == "reserve":
            reserve_id = op["id"]
            sku = op["sku"]
            qty = op["qty"]
            if (
                reserve_id in active
                or sku not in stock
                or stock[sku]["free"] < qty
            ):
                failed.append(index)
            else:
                stock[sku]["free"] -= qty
                stock[sku]["reserved"] += qty
                active[reserve_id] = (sku, qty)

        elif kind == "cancel":
            reserve_id = op["id"]
            if reserve_id not in active:
                failed.append(index)
            else:
                sku, qty = active.pop(reserve_id)
                stock[sku]["free"] += qty
                stock[sku]["reserved"] -= qty

        else:
            failed.append(index)

    result_stock = {
        sku: {
            "free": balances["free"],
            "reserved": balances["reserved"],
        }
        for sku, balances in stock.items()
    }
    return {"stock": result_stock, "failed": failed}


def prove(data, result):
    sim = {}
    for sku, qty in data.get("stock", {}).items():
        sim[sku] = {"free": qty, "reserved": 0}

    required_skus = set(data.get("stock", {}).keys())
    active = {}
    expected_failed = []

    result_stock = result.get("stock", {})
    result_failed = result.get("failed", [])

    for index, op in enumerate(data.get("ops", [])):
        kind = op.get("op")
        passed = False

        if kind == "in":
            sku = op["sku"]
            qty = op["qty"]
            required_skus.add(sku)
            existed = sku in sim
            if not existed:
                sim[sku] = {"free": 0, "reserved": 0}

            before_free = sim[sku]["free"]
            before_reserved = sim[sku]["reserved"]
            sim[sku]["free"] += qty
            after_free = sim[sku]["free"]
            after_reserved = sim[sku]["reserved"]

            emit(
                "M-APP",
                "APP.OP.IN",
                "c-1",
                level="INFO",
                req=["REQ-0001"],
                detail={
                    "outcome": "applied",
                    "free_equals_before_plus_qty": after_free == before_free + qty,
                    "free_delta": after_free - before_free,
                    "reserved_delta": after_reserved - before_reserved,
                    "created": not existed,
                },
            )
            passed = True

        elif kind == "out":
            sku = op["sku"]
            qty = op["qty"]

            if sku not in sim:
                emit(
                    "M-APP",
                    "APP.OP.OUT.FAIL",
                    "c-1",
                    level="INFO",
                    req=["REQ-0002"],
                    detail={
                        "reason": "sku_not_found",
                        "mutated": False,
                        "free_delta": 0,
                        "reserved_delta": 0,
                    },
                )
            elif sim[sku]["free"] < qty:
                emit(
                    "M-APP",
                    "APP.OP.OUT.FAIL",
                    "c-1",
                    level="INFO",
                    req=["REQ-0002"],
                    detail={
                        "reason": "insufficient_free",
                        "mutated": False,
                        "free_delta": 0,
                        "reserved_delta": 0,
                    },
                )
            else:
                before_free = sim[sku]["free"]
                before_reserved = sim[sku]["reserved"]
                sim[sku]["free"] -= qty
                after_free = sim[sku]["free"]
                after_reserved = sim[sku]["reserved"]

                emit(
                    "M-APP",
                    "APP.OP.OUT.OK",
                    "c-1",
                    level="INFO",
                    req=["REQ-0002"],
                    detail={
                        "outcome": "applied",
                        "free_equals_before_minus_qty": after_free == before_free - qty,
                        "free_delta": after_free - before_free,
                        "reserved_delta": after_reserved - before_reserved,
                        "free_after": after_free,
                        "reserved_after": after_reserved,
                    },
                )
                passed = True

        elif kind == "reserve":
            reserve_id = op["id"]
            sku = op["sku"]
            qty = op["qty"]

            if reserve_id in active:
                emit(
                    "M-APP",
                    "APP.OP.RESERVE.FAIL",
                    "c-1",
                    level="INFO",
                    req=["REQ-0003"],
                    detail={
                        "reason": "reserve_id_already_active",
                        "mutated": False,
                        "free_delta": 0,
                        "reserved_delta": 0,
                    },
                )
            elif sku not in sim:
                emit(
                    "M-APP",
                    "APP.OP.RESERVE.FAIL",
                    "c-1",
                    level="INFO",
                    req=["REQ-0003"],
                    detail={
                        "reason": "sku_not_found",
                        "mutated": False,
                        "free_delta": 0,
                        "reserved_delta": 0,
                    },
                )
            elif sim[sku]["free"] < qty:
                emit(
                    "M-APP",
                    "APP.OP.RESERVE.FAIL",
                    "c-1",
                    level="INFO",
                    req=["REQ-0003"],
                    detail={
                        "reason": "insufficient_free",
                        "mutated": False,
                        "free_delta": 0,
                        "reserved_delta": 0,
                    },
                )
            else:
                before_free = sim[sku]["free"]
                before_reserved = sim[sku]["reserved"]
                sim[sku]["free"] -= qty
                sim[sku]["reserved"] += qty
                after_free = sim[sku]["free"]
                after_reserved = sim[sku]["reserved"]
                active[reserve_id] = (sku, qty)

                emit(
                    "M-APP",
                    "APP.OP.RESERVE.OK",
                    "c-1",
                    level="INFO",
                    req=["REQ-0003"],
                    detail={
                        "outcome": "applied",
                        "transfer_exact": (
                            after_free == before_free - qty
                            and after_reserved == before_reserved + qty
                        ),
                        "free_delta": after_free - before_free,
                        "reserved_delta": after_reserved - before_reserved,
                        "free_after": after_free,
                        "reserved_after": after_reserved,
                        "id_active_before": False,
                    },
                )
                passed = True

        elif kind == "cancel":
            reserve_id = op["id"]

            if reserve_id not in active:
                emit(
                    "M-APP",
                    "APP.OP.CANCEL.FAIL",
                    "c-1",
                    level="INFO",
                    req=["REQ-0004"],
                    detail={
                        "reason": "reserve_not_found_or_inactive",
                        "mutated": False,
                        "free_delta": 0,
                        "reserved_delta": 0,
                    },
                )
            else:
                sku, reserved_qty = active.pop(reserve_id)
                before_free = sim[sku]["free"]
                before_reserved = sim[sku]["reserved"]
                sim[sku]["free"] += reserved_qty
                sim[sku]["reserved"] -= reserved_qty
                after_free = sim[sku]["free"]
                after_reserved = sim[sku]["reserved"]

                emit(
                    "M-APP",
                    "APP.OP.CANCEL.OK",
                    "c-1",
                    level="INFO",
                    req=["REQ-0004"],
                    detail={
                        "outcome": "applied",
                        "transfer_exact": (
                            after_free == before_free + reserved_qty
                            and after_reserved == before_reserved - reserved_qty
                        ),
                        "id_active_before": True,
                        "id_active_after": False,
                        "free_delta": after_free - before_free,
                        "reserved_delta": after_reserved - before_reserved,
                        "free_after": after_free,
                        "reserved_after": after_reserved,
                    },
                )
                passed = True

        if not passed:
            expected_failed.append(index)

        emit(
            "M-APP",
            "APP.OP.RESULT",
            "c-1",
            level="INFO",
            req=["REQ-0005"],
            detail={
                "op_index": index,
                "passed": passed,
                "listed_in_failed": index in result_failed,
            },
        )

    failed_unique = len(result_failed) == len(set(result_failed))
    failed_ascending = all(
        result_failed[i] < result_failed[i + 1]
        for i in range(len(result_failed) - 1)
    )

    emit(
        "M-APP",
        "APP.OUTPUT",
        "c-1",
        level="INFO",
        req=["REQ-0001", "REQ-0005"],
        detail={
            "stock_contains_all_initial_and_in_skus": all(
                sku in result_stock for sku in required_skus
            ),
            "failed_matches_rejected_indices": (
                set(result_failed) == set(expected_failed)
                and len(result_failed) == len(expected_failed)
            ),
            "failed_unique": failed_unique,
            "failed_ascending": failed_ascending,
            "index_base": 0,
            "stock_matches_expected": result_stock == sim,
        },
    )


def solve(data):
    result = compute(data)
    prove(data, result)
    return result

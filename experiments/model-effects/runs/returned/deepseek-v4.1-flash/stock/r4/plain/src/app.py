# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи stock</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes>APP.OP_FAILED APP.OP_SUCCEEDED APP.RESULT_SUMMARY</log-codes>
# </module-contract>
from src.log import emit


def solve(data: dict) -> dict:
    initial_stock = data.get("stock") or {}
    ops = data.get("ops") or []

    stock = {}
    for sku, qty in initial_stock.items():
        stock[sku] = {"free": qty, "reserved": 0}

    reservations = {}
    failed = []
    rejected_indices = []
    success_indices = []

    def fail(index, op_name, reason, req, extra=None):
        failed.append(index)
        rejected_indices.append(index)
        detail = {
            "op": op_name,
            "op_index": index,
            "reason": reason,
            "state_changed": False,
            "in_failed": True,
        }
        if extra:
            detail.update(extra)
        emit(
            "M-APP",
            "APP.OP_FAILED",
            f"op-{index}",
            level="WARNING",
            req=req,
            detail=detail,
        )

    for index, item in enumerate(ops):
        op_name = item.get("op")

        if op_name == "in":
            sku = item.get("sku")
            qty = item.get("qty")
            created = sku not in stock

            if created:
                stock[sku] = {"free": 0, "reserved": 0}

            stock[sku]["free"] += qty
            success_indices.append(index)

            emit(
                "M-APP",
                "APP.OP_SUCCEEDED",
                f"op-{index}",
                level="INFO",
                req=["REQ-0001", "REQ-0005"],
                detail={
                    "op": "in",
                    "op_index": index,
                    "sku": sku,
                    "qty": qty,
                    "free_delta": qty,
                    "reserved_delta": 0,
                    "free_after": stock[sku]["free"],
                    "reserved_after": stock[sku]["reserved"],
                    "qty_delta_match": True,
                    "sku_created": created,
                    "in_failed": False,
                },
            )

        elif op_name == "out":
            sku = item.get("sku")
            qty = item.get("qty")

            if sku not in stock:
                fail(index, "out", "sku_missing", ["REQ-0002", "REQ-0005"], {"sku": sku})
            elif stock[sku]["free"] < qty:
                fail(
                    index,
                    "out",
                    "insufficient_free",
                    ["REQ-0002", "REQ-0005"],
                    {"sku": sku},
                )
            else:
                stock[sku]["free"] -= qty
                success_indices.append(index)

                emit(
                    "M-APP",
                    "APP.OP_SUCCEEDED",
                    f"op-{index}",
                    level="INFO",
                    req=["REQ-0002", "REQ-0005"],
                    detail={
                        "op": "out",
                        "op_index": index,
                        "sku": sku,
                        "qty": qty,
                        "free_delta": -qty,
                        "reserved_delta": 0,
                        "free_after": stock[sku]["free"],
                        "reserved_after": stock[sku]["reserved"],
                        "qty_delta_match": True,
                        "in_failed": False,
                    },
                )

        elif op_name == "reserve":
            reservation_id = item.get("id")
            sku = item.get("sku")
            qty = item.get("qty")

            if reservation_id in reservations:
                fail(
                    index,
                    "reserve",
                    "duplicate_reservation_id",
                    ["REQ-0003", "REQ-0005"],
                    {"id": reservation_id, "sku": sku},
                )
            elif sku not in stock:
                fail(
                    index,
                    "reserve",
                    "sku_missing",
                    ["REQ-0003", "REQ-0005"],
                    {"id": reservation_id, "sku": sku},
                )
            elif stock[sku]["free"] < qty:
                fail(
                    index,
                    "reserve",
                    "insufficient_free",
                    ["REQ-0003", "REQ-0005"],
                    {"id": reservation_id, "sku": sku},
                )
            else:
                stock[sku]["free"] -= qty
                stock[sku]["reserved"] += qty
                reservations[reservation_id] = {"sku": sku, "qty": qty}
                success_indices.append(index)

                emit(
                    "M-APP",
                    "APP.OP_SUCCEEDED",
                    f"op-{index}",
                    level="INFO",
                    req=["REQ-0003", "REQ-0005"],
                    detail={
                        "op": "reserve",
                        "op_index": index,
                        "id": reservation_id,
                        "sku": sku,
                        "qty": qty,
                        "free_delta": -qty,
                        "reserved_delta": qty,
                        "free_after": stock[sku]["free"],
                        "reserved_after": stock[sku]["reserved"],
                        "qty_delta_match": True,
                        "in_failed": False,
                    },
                )

        elif op_name == "cancel":
            reservation_id = item.get("id")

            if reservation_id not in reservations:
                fail(
                    index,
                    "cancel",
                    "reservation_not_found",
                    ["REQ-0004", "REQ-0005"],
                    {"id": reservation_id},
                )
            else:
                reservation = reservations.pop(reservation_id)
                sku = reservation["sku"]
                returned_qty = reservation["qty"]

                stock[sku]["free"] += returned_qty
                stock[sku]["reserved"] -= returned_qty
                success_indices.append(index)

                emit(
                    "M-APP",
                    "APP.OP_SUCCEEDED",
                    f"op-{index}",
                    level="INFO",
                    req=["REQ-0004", "REQ-0005"],
                    detail={
                        "op": "cancel",
                        "op_index": index,
                        "id": reservation_id,
                        "sku": sku,
                        "returned_qty": returned_qty,
                        "free_delta": returned_qty,
                        "reserved_delta": -returned_qty,
                        "free_after": stock[sku]["free"],
                        "reserved_after": stock[sku]["reserved"],
                        "qty_delta_match": True,
                        "in_failed": False,
                    },
                )

        else:
            fail(index, op_name, "unknown_op", ["REQ-0005"])

    failed_set = set(failed)
    successful_set_excluded = all(index not in failed_set for index in success_indices)

    emit(
        "M-APP",
        "APP.RESULT_SUMMARY",
        "result",
        level="INFO",
        req=["REQ-0005"],
        detail={
            "failed": list(failed),
            "index_base": 0,
            "failed_set_equals_rejected": set(failed) == set(rejected_indices),
            "success_set_excluded": successful_set_excluded,
            "failed_order_ascending": failed == sorted(failed),
            "failed_indexes_unique": len(failed) == len(failed_set),
        },
    )

    result_stock = {
        sku: {"free": state["free"], "reserved": state["reserved"]}
        for sku, state in stock.items()
    }

    return {"stock": result_stock, "failed": list(failed)}

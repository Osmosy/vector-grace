# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи packing</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes>APP.BOX.FIT_CHECK APP.BOX.OPENED APP.ITEM.MULTI_DISPOSITION APP.ITEM.NON_FIRST_FIT APP.ITEM.OUTCOME_CHECK APP.ITEM.OVERWEIGHT_UNHANDLED APP.ITEM.PLACED APP.ITEM.REJECTED APP.ITEM.UNACCOUNTED APP.RUN.COMPLETE</log-codes>
# </module-contract>
from src.log import emit


def solve(data: dict) -> dict:
    limit = data["limit"]
    items = data.get("items", [])

    boxes = []
    rejected = []
    outcomes = [[] for _ in items]
    first_fit_violation_count = 0

    for index, item in enumerate(items):
        item_id = item["id"]
        weight = item["weight"]
        fragile = bool(item.get("fragile", False))
        overweight = weight > limit

        if overweight:
            rejected.append(item_id)
            outcomes[index].append("rejected")
            emit(
                "M-APP",
                "APP.ITEM.REJECTED",
                "c-1",
                level="INFO",
                req=["REQ-0004", "REQ-0005"],
                detail={
                    "item_id": item_id,
                    "item_fragile": fragile,
                    "overweight": True,
                    "weight": weight,
                    "limit": limit,
                    "reason": "over_limit",
                },
            )
            continue

        if fragile:
            box_id = f"B{len(boxes) + 1}"
            box = {
                "id": box_id,
                "weight": 0,
                "items": [],
                "fragile_only": True,
            }
            boxes.append(box)
            emit(
                "M-APP",
                "APP.BOX.OPENED",
                "c-1",
                level="INFO",
                req=["REQ-0003", "REQ-0005"],
                detail={
                    "box": box_id,
                    "fragile_only": True,
                },
            )

            box["weight"] = weight
            box["items"].append(item_id)
            outcomes[index].append("placed")

            box_weight_after = box["weight"]
            limit_excess = box_weight_after - limit
            emit(
                "M-APP",
                "APP.ITEM.PLACED",
                "c-1",
                level="INFO",
                req=["REQ-0001", "REQ-0003", "REQ-0005"],
                detail={
                    "item_id": item_id,
                    "item_fragile": True,
                    "overweight": False,
                    "weight": weight,
                    "limit": limit,
                    "box": box_id,
                    "box_weight_after": box_weight_after,
                    "limit_excess": limit_excess,
                    "opened_new_box": True,
                    "box_contains_fragile": True,
                    "box_item_count_after": len(box["items"]),
                },
            )
            continue

        chosen_index = None
        for box_index, box in enumerate(boxes):
            fits = (not box["fragile_only"]) and (box["weight"] + weight <= limit)
            skipped_before_choice = not fits

            emit(
                "M-APP",
                "APP.BOX.FIT_CHECK",
                "c-1",
                level="INFO",
                req=["REQ-0001", "REQ-0002"],
                detail={
                    "item_id": item_id,
                    "item_fragile": False,
                    "box": box["id"],
                    "fits": fits,
                    "skipped_before_choice": skipped_before_choice,
                },
            )

            if fits:
                chosen_index = box_index
                break

        if chosen_index is None:
            opened_new_box = True
            box_id = f"B{len(boxes) + 1}"
            box = {
                "id": box_id,
                "weight": 0,
                "items": [],
                "fragile_only": False,
            }
            boxes.append(box)
            chosen_index = len(boxes) - 1
            emit(
                "M-APP",
                "APP.BOX.OPENED",
                "c-1",
                level="INFO",
                req=["REQ-0002", "REQ-0005"],
                detail={
                    "box": box_id,
                    "fragile_only": False,
                },
            )
        else:
            opened_new_box = False
            if chosen_index != 0:
                for earlier_index in range(chosen_index):
                    earlier_box = boxes[earlier_index]
                    earlier_fits = (
                        not earlier_box["fragile_only"]
                        and earlier_box["weight"] + weight <= limit
                    )
                    if earlier_fits:
                        first_fit_violation_count += 1
                        emit(
                            "M-APP",
                            "APP.ITEM.NON_FIRST_FIT",
                            "c-1",
                            level="WARNING",
                            req=["REQ-0002"],
                            detail={
                                "item_id": item_id,
                                "item_fragile": False,
                            },
                        )
                        break

        box = boxes[chosen_index]
        box["weight"] += weight
        box["items"].append(item_id)
        outcomes[index].append("placed")

        box_weight_after = box["weight"]
        limit_excess = box_weight_after - limit
        emit(
            "M-APP",
            "APP.ITEM.PLACED",
            "c-1",
            level="INFO",
            req=["REQ-0001", "REQ-0002", "REQ-0005"],
            detail={
                "item_id": item_id,
                "item_fragile": False,
                "overweight": False,
                "weight": weight,
                "limit": limit,
                "box": box["id"],
                "box_weight_after": box_weight_after,
                "limit_excess": limit_excess,
                "opened_new_box": opened_new_box,
                "box_contains_fragile": box["fragile_only"],
                "box_item_count_after": len(box["items"]),
            },
        )

    unaccounted_item_count = 0
    multiple_outcome_item_count = 0

    for index, item in enumerate(items):
        item_id = item["id"]
        outcome_count = len(outcomes[index])
        emit(
            "M-APP",
            "APP.ITEM.OUTCOME_CHECK",
            "c-1",
            level="INFO",
            req=["REQ-0005"],
            detail={
                "item_id": item_id,
                "outcome_count": outcome_count,
            },
        )

        if outcome_count == 0:
            unaccounted_item_count += 1
            emit(
                "M-APP",
                "APP.ITEM.UNACCOUNTED",
                "c-1",
                level="WARNING",
                req=["REQ-0005"],
                detail={
                    "item_id": item_id,
                },
            )
        elif outcome_count > 1:
            multiple_outcome_item_count += 1
            emit(
                "M-APP",
                "APP.ITEM.MULTI_DISPOSITION",
                "c-1",
                level="WARNING",
                req=["REQ-0005"],
                detail={
                    "item_id": item_id,
                    "outcome_count": outcome_count,
                },
            )

    box_over_limit_count = sum(1 for box in boxes if box["weight"] > limit)
    fragile_not_alone_count = sum(
        1
        for box in boxes
        if box["fragile_only"] and len(box["items"]) != 1
    )

    fragile_not_boxed_count = 0
    fragile_wrongly_rejected_count = 0
    overweight_not_rejected_count = 0

    for index, item in enumerate(items):
        weight = item["weight"]
        fragile = bool(item.get("fragile", False))
        item_outcomes = outcomes[index]

        if weight > limit and "rejected" not in item_outcomes:
            overweight_not_rejected_count += 1
            emit(
                "M-APP",
                "APP.ITEM.OVERWEIGHT_UNHANDLED",
                "c-1",
                level="WARNING",
                req=["REQ-0004"],
                detail={
                    "item_id": item["id"],
                    "item_fragile": fragile,
                    "weight": weight,
                    "limit": limit,
                },
            )

        if fragile and weight <= limit:
            if "placed" not in item_outcomes:
                fragile_not_boxed_count += 1
            if "rejected" in item_outcomes:
                fragile_wrongly_rejected_count += 1

    emit(
        "M-APP",
        "APP.RUN.COMPLETE",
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
            "item_count": len(items),
            "box_count": len(boxes),
            "rejected_count": len(rejected),
            "box_over_limit_count": box_over_limit_count,
            "first_fit_violation_count": first_fit_violation_count,
            "fragile_not_alone_count": fragile_not_alone_count,
            "fragile_not_boxed_count": fragile_not_boxed_count,
            "fragile_wrongly_rejected_count": fragile_wrongly_rejected_count,
            "overweight_not_rejected_count": overweight_not_rejected_count,
            "unaccounted_item_count": unaccounted_item_count,
            "multiple_outcome_item_count": multiple_outcome_item_count,
        },
    )

    return {
        "boxes": [box["items"] for box in boxes],
        "rejected": rejected,
    }

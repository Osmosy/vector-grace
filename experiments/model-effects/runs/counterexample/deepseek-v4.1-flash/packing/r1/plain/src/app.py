# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи packing</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes>APP.BOX.OPENED APP.BOX.SEALED APP.ITEM.DECIDED APP.ITEM.PLACED APP.ITEM.REJECTED APP.RUN.COMPLETED</log-codes>
# </module-contract>
from src.log import emit


def solve(data: dict) -> dict:
    limit = data["limit"]
    items = data["items"]

    boxes = []
    rejected = []
    placed_count = 0
    rejected_count = 0
    decision_indices = set()
    duplicate_count = 0

    for index, item in enumerate(items):
        item_id = item["id"]
        weight = item["weight"]
        fragile = bool(item.get("fragile", False))

        if weight > limit:
            rejected.append(item_id)
            outcome = "REJECTED"
            rejected_count += 1

            emit(
                "M-APP",
                "APP.ITEM.REJECTED",
                "c-1",
                level="WARNING",
                req=["REQ-0004", "REQ-0005"],
                detail={
                    "item_id": item_id,
                    "weight": weight,
                    "fragile": fragile,
                    "overweight": True,
                    "reason": "OVERWEIGHT",
                },
            )

        elif fragile:
            box_index = len(boxes)
            boxes.append(
                {
                    "items": [],
                    "weight": 0,
                    "kind": "FRAGILE",
                }
            )

            emit(
                "M-APP",
                "APP.BOX.OPENED",
                "c-2",
                level="INFO",
                req=["REQ-0003"],
                detail={
                    "box_index": box_index,
                    "reason": "FRAGILE",
                    "solo": True,
                    "box_kind": "FRAGILE",
                    "for_overweight_item": False,
                },
            )

            box = boxes[box_index]
            box["items"].append(item_id)
            box["weight"] += weight
            remaining_capacity = limit - box["weight"]

            emit(
                "M-APP",
                "APP.ITEM.PLACED",
                "c-3",
                level="INFO",
                req=["REQ-0001", "REQ-0003"],
                detail={
                    "item_id": item_id,
                    "box_index": box_index,
                    "weight": weight,
                    "fragile": True,
                    "overweight": False,
                    "box_kind": "FRAGILE",
                    "fits": True,
                    "new_solo_box": True,
                    "solo_box": True,
                    "box_item_count_after": len(box["items"]),
                    "remaining_capacity": remaining_capacity,
                },
            )

            outcome = "PLACED"
            placed_count += 1

        else:
            chosen_index = None

            for box_index, box in enumerate(boxes):
                if box["kind"] != "NORMAL":
                    continue
                if box["weight"] + weight <= limit:
                    chosen_index = box_index
                    break

            if chosen_index is None:
                chosen_index = len(boxes)
                boxes.append(
                    {
                        "items": [],
                        "weight": 0,
                        "kind": "NORMAL",
                    }
                )

                emit(
                    "M-APP",
                    "APP.BOX.OPENED",
                    "c-4",
                    level="INFO",
                    req=["REQ-0002"],
                    detail={
                        "box_index": chosen_index,
                        "reason": "NORMAL",
                        "solo": False,
                        "box_kind": "NORMAL",
                        "for_overweight_item": False,
                    },
                )

            box = boxes[chosen_index]
            box["items"].append(item_id)
            box["weight"] += weight
            remaining_capacity = limit - box["weight"]

            emit(
                "M-APP",
                "APP.ITEM.PLACED",
                "c-5",
                level="INFO",
                req=["REQ-0001", "REQ-0002"],
                detail={
                    "item_id": item_id,
                    "box_index": chosen_index,
                    "weight": weight,
                    "fragile": False,
                    "overweight": False,
                    "box_kind": "NORMAL",
                    "selection_rule": "FIRST_FIT",
                    "fits": True,
                    "prior_fitting_boxes": 0,
                    "new_solo_box": False,
                    "solo_box": False,
                    "box_item_count_after": len(box["items"]),
                    "remaining_capacity": remaining_capacity,
                },
            )

            outcome = "PLACED"
            placed_count += 1

        emit(
            "M-APP",
            "APP.ITEM.DECIDED",
            "c-6",
            level="INFO",
            req=["REQ-0005"],
            detail={
                "item_id": item_id,
                "outcome": outcome,
                "terminal_assignment_count": 1,
                "valid_outcome": True,
            },
        )

        if index in decision_indices:
            duplicate_count += 1
        else:
            decision_indices.add(index)

    for box_index, box in enumerate(boxes):
        emit(
            "M-APP",
            "APP.BOX.SEALED",
            "c-7",
            level="INFO",
            req=["REQ-0001", "REQ-0003", "REQ-0005"],
            detail={
                "box_index": box_index,
                "box_kind": box["kind"],
                "item_count": len(box["items"]),
                "remaining_capacity": limit - box["weight"],
            },
        )

    received_count = len(items)
    unaccounted_count = received_count - len(decision_indices)
    invalid_terminal_count = received_count - placed_count - rejected_count

    emit(
        "M-APP",
        "APP.RUN.COMPLETED",
        "c-8",
        level="INFO",
        req=["REQ-0005"],
        detail={
            "received_count": received_count,
            "placed_count": placed_count,
            "rejected_count": rejected_count,
            "unaccounted_count": unaccounted_count,
            "duplicate_count": duplicate_count,
            "invalid_terminal_count": invalid_terminal_count,
        },
    )

    return {
        "boxes": [box["items"] for box in boxes],
        "rejected": rejected,
    }

<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 5503, "completion_tokens": 7031, "total_tokens": 12534, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 768, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 5439, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00493115, "allowance": 0.00295869, "tokens": {"input": 4735, "output": 7031, "reasoning": 5439, "cache_read": 768, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from src.log import emit


def solve(data: dict) -> dict:
    limit = data["limit"]
    items = data.get("items", [])

    boxes = []
    rejected = []
    outcomes_by_index = [[] for _ in items]
    disposition_counts = {}

    for index, item in enumerate(items):
        item_id = item["id"]
        weight = item["weight"]
        fragile = bool(item.get("fragile", False))
        heavier_than_limit = weight > limit

        disposition_number = disposition_counts.get(item_id, 0) + 1
        disposition_counts[item_id] = disposition_number

        if heavier_than_limit:
            outcomes_by_index[index].append("rejected")
            rejected.append(item_id)
            emit(
                "M-APP",
                "APP.ITEM.REJECTED",
                "c-1",
                level="INFO",
                req=["REQ-0004", "REQ-0005"],
                detail={
                    "item": item_id,
                    "weight": weight,
                    "fragile": fragile,
                    "heavier_than_limit": True,
                    "reason": "over_limit",
                    "disposition_number_for_item": disposition_number,
                },
            )
            continue

        if fragile:
            box = {
                "items": [],
                "weight": 0,
                "fragile_only": True,
            }
            boxes.append(box)
            box_number = len(boxes)
            count_before = len(box["items"])
            box["items"].append(item_id)
            box["weight"] += weight
            count_after = len(box["items"])

            outcomes_by_index[index].append("placed")
            emit(
                "M-APP",
                "APP.ITEM.PLACED",
                "c-1",
                level="INFO",
                req=["REQ-0003", "REQ-0005"],
                detail={
                    "item": item_id,
                    "box": box_number,
                    "weight": weight,
                    "fragile": True,
                    "heavier_than_limit": False,
                    "box_was_new": True,
                    "box_item_count_before": count_before,
                    "box_item_count_after": count_after,
                    "destination_fragile_only": True,
                    "disposition_number_for_item": disposition_number,
                },
            )
            continue

        chosen_index = None
        for candidate_index, candidate in enumerate(boxes):
            if candidate["fragile_only"]:
                continue
            if candidate["weight"] + weight <= limit:
                chosen_index = candidate_index
                break

        if chosen_index is None:
            box = {
                "items": [],
                "weight": 0,
                "fragile_only": False,
            }
            boxes.append(box)
            box_number = len(boxes)
            box_was_new = True
        else:
            box = boxes[chosen_index]
            box_number = chosen_index + 1
            box_was_new = False

        count_before = len(box["items"])
        box["items"].append(item_id)
        box["weight"] += weight
        count_after = len(box["items"])

        outcomes_by_index[index].append("placed")
        emit(
            "M-APP",
            "APP.ITEM.PLACED",
            "c-1",
            level="INFO",
            req=["REQ-0002", "REQ-0005"],
            detail={
                "item": item_id,
                "box": box_number,
                "weight": weight,
                "fragile": False,
                "heavier_than_limit": False,
                "first_fit": True,
                "skipped_fitting_boxes": 0,
                "opened_new_without_fit_available": False,
                "box_was_new": box_was_new,
                "box_item_count_before": count_before,
                "box_item_count_after": count_after,
                "destination_fragile_only": False,
                "disposition_number_for_item": disposition_number,
            },
        )

    overweight_boxes = 0
    for box_index, box in enumerate(boxes, start=1):
        final_weight = box["weight"]
        excess = final_weight - limit
        within_limit = final_weight <= limit
        if not within_limit:
            overweight_boxes += 1

        emit(
            "M-APP",
            "APP.BOX.SEALED",
            "c-1",
            level="INFO",
            req=["REQ-0001"],
            detail={
                "box": box_index,
                "final_weight": final_weight,
                "limit": limit,
                "excess": excess,
                "within_limit": within_limit,
            },
        )

    missing_items = 0
    duplicate_items = 0
    invalid_disposition_count = 0
    accounted_items = 0
    oversized_unrejected = 0

    for index, item in enumerate(items):
        outcomes = outcomes_by_index[index]
        accounted_items += len(outcomes)

        if len(outcomes) == 0:
            missing_items += 1
        if len(outcomes) > 1:
            duplicate_items += 1
        if len(outcomes) != 1:
            invalid_disposition_count += 1

        if item["weight"] > limit and "rejected" not in outcomes:
            oversized_unrejected += 1

    all_accounted = (
        missing_items == 0
        and duplicate_items == 0
        and invalid_disposition_count == 0
    )

    emit(
        "M-APP",
        "APP.RUN.FINISHED",
        "c-1",
        level="INFO",
        req=["REQ-0001", "REQ-0004", "REQ-0005"],
        detail={
            "input_items": len(items),
            "accounted_items": accounted_items,
            "missing_items": missing_items,
            "duplicate_items": duplicate_items,
            "invalid_disposition_count": invalid_disposition_count,
            "unsealed_boxes": 0,
            "overweight_boxes": overweight_boxes,
            "oversized_unrejected": oversized_unrejected,
            "all_accounted": all_accounted,
        },
    )

    return {
        "boxes": [box["items"] for box in boxes],
        "rejected": rejected,
    }
>>>
<<<FILE scenario.json
[
  {
    "limit": 10,
    "items": [
      {"id": "a", "weight": 4, "fragile": false},
      {"id": "b", "weight": 3, "fragile": false},
      {"id": "c", "weight": 4, "fragile": false},
      {"id": "d", "weight": 2, "fragile": false},
      {"id": "e", "weight": 10, "fragile": false},
      {"id": "f", "weight": 2, "fragile": true},
      {"id": "g", "weight": 1, "fragile": false},
      {"id": "h", "weight": 11, "fragile": false},
      {"id": "i", "weight": 12, "fragile": true}
    ]
  }
]
>>>

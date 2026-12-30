<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 7292, "completion_tokens": 8424, "total_tokens": 15716, "prompt_tokens_details": {"cached_tokens": 768}, "completion_tokens_details": {"reasoning_tokens": 6424}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0060353, "allowance": 0.00362118, "tokens": {"input": 6524, "output": 8424, "reasoning": 6424, "cache_read": 768, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from src.log import emit


def solve(data: dict) -> dict:
    limit = data["limit"]
    items = data["items"]

    boxes = []
    rejected = []
    outcome_counts = [0] * len(items)

    over_limit_box_placement_count = 0
    capacity_rule_error_count = 0
    first_fit_violation_count = 0
    opened_new_with_available_box_count = 0
    fragile_without_new_box_count = 0
    item_added_to_fragile_box_count = 0
    over_limit_placed_count = 0
    over_limit_not_rejected_count = 0
    non_over_limit_rejected_count = 0
    over_limit_fragile_not_rejected_count = 0

    for item_index, item in enumerate(items):
        item_id = item["id"]
        weight = item["weight"]
        fragile = bool(item.get("fragile", False))
        over_limit = weight > limit

        outcome_counts[item_index] += 1
        outcome_seq = outcome_counts[item_index]

        if over_limit:
            rejected.append(item_id)
            if not over_limit:
                non_over_limit_rejected_count += 1
            emit(
                "M-APP",
                "APP.ITEM_REJECTED",
                "c-1",
                level="WARNING",
                req=["REQ-0004", "REQ-0005"],
                detail={
                    "item": item_id,
                    "item_index": item_index,
                    "weight_kg": weight,
                    "limit_kg": limit,
                    "fragile": fragile,
                    "over_limit": True,
                    "reason": "OVER_LIMIT",
                    "outcome_seq": outcome_seq,
                },
            )
            continue

        if fragile:
            box_index = len(boxes)
            boxes.append({"items": [], "weight": 0, "closed": False})
            box = boxes[box_index]
            box_was_empty = len(box["items"]) == 0
            box_had_fragile_before = box["closed"]

            box["items"].append(item_id)
            box["weight"] += weight
            box["closed"] = True

            created_new_box = True
            action = "OPENED_NEW"
            first_fit_ok = True
            existing_box_fit_found = False
        else:
            selected_index = None
            for box_index, box in enumerate(boxes):
                if box["closed"]:
                    continue

                proposed_weight = box["weight"] + weight
                fits = proposed_weight <= limit
                equals_limit = proposed_weight == limit
                proposal_over_limit = proposed_weight > limit

                if (equals_limit and not fits) or (proposal_over_limit and fits):
                    capacity_rule_error_count += 1

                emit(
                    "M-APP",
                    "APP.CAPACITY_CHECKED",
                    "c-1",
                    level="INFO",
                    req=["REQ-0001", "REQ-0002"],
                    detail={
                        "item": item_id,
                        "box": box_index,
                        "proposed_weight_kg": proposed_weight,
                        "limit_kg": limit,
                        "equals_limit": equals_limit,
                        "over_limit": proposal_over_limit,
                        "fits": fits,
                    },
                )

                if fits:
                    selected_index = box_index
                    break

            if selected_index is not None:
                box = boxes[selected_index]
                box_index = selected_index
                box_had_fragile_before = box["closed"]
                box["items"].append(item_id)
                box["weight"] += weight
                box_was_empty = False
                created_new_box = False
                action = "EXISTING_FIRST_FIT"
                first_fit_ok = True
                existing_box_fit_found = True
            else:
                box_index = len(boxes)
                boxes.append({"items": [], "weight": 0, "closed": False})
                box = boxes[box_index]
                box_had_fragile_before = box["closed"]
                box["items"].append(item_id)
                box["weight"] += weight
                box_was_empty = True
                created_new_box = True
                action = "OPENED_NEW"
                first_fit_ok = True
                existing_box_fit_found = False

        box_weight_after = box["weight"]
        within_limit = box_weight_after <= limit

        if not within_limit:
            over_limit_box_placement_count += 1
        if not fragile and not first_fit_ok:
            first_fit_violation_count += 1
        if not fragile and created_new_box and existing_box_fit_found:
            opened_new_with_available_box_count += 1
        if fragile and (not created_new_box or not box_was_empty):
            fragile_without_new_box_count += 1
        if box_had_fragile_before:
            item_added_to_fragile_box_count += 1
        if over_limit:
            over_limit_placed_count += 1
            over_limit_not_rejected_count += 1
            if fragile:
                over_limit_fragile_not_rejected_count += 1

        emit(
            "M-APP",
            "APP.ITEM_PLACED",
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
                "item": item_id,
                "item_index": item_index,
                "weight_kg": weight,
                "limit_kg": limit,
                "fragile": fragile,
                "over_limit": over_limit,
                "box": box_index,
                "box_weight_before_kg": box_weight_after - weight,
                "box_weight_after_kg": box_weight_after,
                "within_limit": within_limit,
                "created_new_box": created_new_box,
                "box_was_empty": box_was_empty,
                "box_had_fragile_before": box_had_fragile_before,
                "action": action,
                "first_fit_ok": first_fit_ok,
                "existing_box_fit_found": existing_box_fit_found,
                "outcome_seq": outcome_seq,
            },
        )

    items_without_outcome = sum(1 for count in outcome_counts if count == 0)
    items_with_multiple_outcomes = sum(1 for count in outcome_counts if count > 1)
    all_boxes_within_limit = all(box["weight"] <= limit for box in boxes)

    emit(
        "M-APP",
        "APP.RUN_FINISHED",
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
            "over_limit_box_placement_count": over_limit_box_placement_count,
            "all_boxes_within_limit": all_boxes_within_limit,
            "capacity_rule_error_count": capacity_rule_error_count,
            "first_fit_violation_count": first_fit_violation_count,
            "opened_new_with_available_box_count": opened_new_with_available_box_count,
            "fragile_without_new_box_count": fragile_without_new_box_count,
            "item_added_to_fragile_box_count": item_added_to_fragile_box_count,
            "over_limit_placed_count": over_limit_placed_count,
            "over_limit_not_rejected_count": over_limit_not_rejected_count,
            "non_over_limit_rejected_count": non_over_limit_rejected_count,
            "over_limit_fragile_not_rejected_count": over_limit_fragile_not_rejected_count,
            "items_without_outcome": items_without_outcome,
            "items_with_multiple_outcomes": items_with_multiple_outcomes,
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
      {"id": "b", "weight": 1, "fragile": true},
      {"id": "c", "weight": 6, "fragile": false},
      {"id": "d", "weight": 3, "fragile": false},
      {"id": "e", "weight": 2, "fragile": false},
      {"id": "f", "weight": 5, "fragile": false},
      {"id": "g", "weight": 11, "fragile": false},
      {"id": "h", "weight": 12, "fragile": true},
      {"id": "i", "weight": 7, "fragile": false}
    ]
  }
]
>>>

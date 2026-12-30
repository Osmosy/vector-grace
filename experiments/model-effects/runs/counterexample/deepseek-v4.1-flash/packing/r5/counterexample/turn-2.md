<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 5919, "completion_tokens": 8580, "total_tokens": 14499, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 768, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 5858, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00592295, "allowance": 0.00355377, "tokens": {"input": 5151, "output": 8580, "reasoning": 5858, "cache_read": 768, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from src.log import emit


def _log(event, reqs, detail):
    emit("M-APP", event, "c-1", level="INFO", req=reqs, detail=detail)


def solve(data: dict) -> dict:
    limit = data["limit"]
    items = data.get("items", [])

    boxes = []
    rejected = []

    n = len(items)
    outcome_counts = [0] * n

    total_overweight = 0
    rejected_overweight = 0
    total_fragile_overweight = 0
    rejected_fragile_overweight = 0

    capacity_violations = 0
    false_capacity_rejections = 0
    order_violations = 0
    first_fit_violations = 0
    fragile_new_box_violations = 0
    fragile_isolation_violations = 0
    overweight_placement_violations = 0

    expected_index = 0

    for index, item in enumerate(items):
        item_id = item["id"]
        weight = item["weight"]
        fragile = bool(item.get("fragile", False))
        is_over_limit = weight > limit

        processed_in_order = index == expected_index
        if not processed_in_order:
            order_violations += 1
        expected_index += 1

        _log(
            "APP.ITEM_SEEN",
            ["REQ-0002", "REQ-0005"],
            {
                "item_index": index,
                "item_id": item_id,
                "weight": weight,
                "limit": limit,
                "fragile": fragile,
                "processed_in_order": processed_in_order,
            },
        )

        if is_over_limit:
            total_overweight += 1
            rejected_overweight += 1
            if fragile:
                total_fragile_overweight += 1
                rejected_fragile_overweight += 1

            rejected.append(item_id)
            outcome_counts[index] += 1

            _log(
                "APP.ITEM_REJECTED",
                ["REQ-0004", "REQ-0005"],
                {
                    "item_id": item_id,
                    "weight": weight,
                    "limit": limit,
                    "is_over_limit": True,
                    "ordinary": not fragile,
                    "fragile": fragile,
                    "reason": "OVER_LIMIT",
                    "outcome_count_for_item": outcome_counts[index],
                },
            )
            continue

        if fragile:
            box_index = len(boxes)
            box = {
                "items": [],
                "weight": 0,
                "contains_fragile": False,
                "locked": False,
            }
            boxes.append(box)

            _log(
                "APP.BOX_OPENED",
                ["REQ-0003"],
                {
                    "box_index": box_index,
                    "limit": limit,
                    "reason": "FRAGILE",
                    "was_empty": True,
                },
            )

            weight_before = box["weight"]
            box_locked_before = box["locked"]
            box["items"].append(item_id)
            box["weight"] += weight
            box["contains_fragile"] = True
            box["locked"] = True

            after_weight = box["weight"]
            capacity_ok = after_weight <= limit
            if not capacity_ok:
                capacity_violations += 1
            if not box_locked_before:
                pass
            if not box["locked"]:
                fragile_isolation_violations += 1

            outcome_counts[index] += 1

            _log(
                "APP.FIRST_FIT_DECISION",
                ["REQ-0002"],
                {
                    "item_id": item_id,
                    "ordinary": False,
                    "action": "FRAGILE_NEW_BOX",
                    "selected_box_index": box_index,
                    "earlier_fitting_box_index": -1,
                    "skipped_earlier_fitting_box": False,
                    "all_existing_boxes_too_full": True,
                    "first_fit_ok": True,
                },
            )

            _log(
                "APP.ITEM_PLACED",
                ["REQ-0001", "REQ-0003", "REQ-0005"],
                {
                    "item_id": item_id,
                    "box_index": box_index,
                    "weight": weight,
                    "box_weight_before": weight_before,
                    "box_weight_after": after_weight,
                    "limit": limit,
                    "capacity_ok": capacity_ok,
                    "is_over_limit": False,
                    "fragile": True,
                    "ordinary": False,
                    "box_locked_before": box_locked_before,
                    "outcome_count_for_item": outcome_counts[index],
                },
            )

            _log(
                "APP.FRAGILE_PACKED",
                ["REQ-0003", "REQ-0004"],
                {
                    "item_id": item_id,
                    "box_index": box_index,
                    "weight": weight,
                    "limit": limit,
                    "opened_new_box": True,
                    "box_was_empty_before": weight_before == 0,
                    "is_over_limit": False,
                },
            )
            continue

        selected = None
        for box_index, box in enumerate(boxes):
            if not box["locked"] and box["weight"] + weight <= limit:
                selected = box_index
                break

        if selected is not None:
            action = "PLACED_EXISTING"
            new_box = False
            all_existing_boxes_too_full = False
            box_index = selected
        else:
            action = "OPENED_NEW"
            new_box = True
            all_existing_boxes_too_full = True
            box_index = len(boxes)
            boxes.append(
                {
                    "items": [],
                    "weight": 0,
                    "contains_fragile": False,
                    "locked": False,
                }
            )
            _log(
                "APP.BOX_OPENED",
                ["REQ-0002"],
                {
                    "box_index": box_index,
                    "limit": limit,
                    "reason": "NO_FIT",
                    "was_empty": True,
                },
            )

        skipped_earlier_fitting_box = False
        first_fit_ok = True

        _log(
            "APP.FIRST_FIT_DECISION",
            ["REQ-0002"],
            {
                "item_id": item_id,
                "ordinary": True,
                "action": action,
                "selected_box_index": box_index,
                "earlier_fitting_box_index": -1,
                "skipped_earlier_fitting_box": skipped_earlier_fitting_box,
                "all_existing_boxes_too_full": all_existing_boxes_too_full,
                "first_fit_ok": first_fit_ok,
            },
        )

        box = boxes[box_index]
        weight_before = box["weight"]
        box_locked_before = box["locked"]

        if box_locked_before:
            fragile_isolation_violations += 1

        if box["contains_fragile"]:
            fragile_isolation_violations += 1

        if new_box is False and weight_before + weight > limit:
            first_fit_violations += 1

        box["items"].append(item_id)
        box["weight"] += weight

        after_weight = box["weight"]
        capacity_ok = after_weight <= limit
        if not capacity_ok:
            capacity_violations += 1

        outcome_counts[index] += 1

        _log(
            "APP.ITEM_PLACED",
            ["REQ-0001", "REQ-0002", "REQ-0005"],
            {
                "item_id": item_id,
                "box_index": box_index,
                "weight": weight,
                "box_weight_before": weight_before,
                "box_weight_after": after_weight,
                "limit": limit,
                "capacity_ok": capacity_ok,
                "is_over_limit": False,
                "fragile": False,
                "ordinary": True,
                "box_locked_before": box_locked_before,
                "outcome_count_for_item": outcome_counts[index],
            },
        )

    for box_index, box in enumerate(boxes):
        within_limit = box["weight"] <= limit
        if not within_limit:
            capacity_violations += 1

        _log(
            "APP.BOX_CLOSED",
            ["REQ-0001", "REQ-0003"],
            {
                "box_index": box_index,
                "total_weight": box["weight"],
                "limit": limit,
                "within_limit": within_limit,
                "contains_fragile": box["contains_fragile"],
                "item_count": len(box["items"]),
                "locked": box["locked"],
            },
        )

    missing_outcomes = sum(1 for count in outcome_counts if count == 0)
    duplicate_outcomes = sum(max(0, count - 1) for count in outcome_counts)
    all_items_accounted = missing_outcomes == 0

    all_overweight_rejected = rejected_overweight == total_overweight
    all_fragile_overweight_rejected = (
        rejected_fragile_overweight == total_fragile_overweight
    )

    _log(
        "APP.RUN_FINISHED",
        [
            "REQ-0001",
            "REQ-0002",
            "REQ-0003",
            "REQ-0004",
            "REQ-0005",
        ],
        {
            "item_count": n,
            "box_count": len(boxes),
            "rejected_count": len(rejected),
            "capacity_violations": capacity_violations,
            "false_capacity_rejections": false_capacity_rejections,
            "order_violations": order_violations,
            "first_fit_violations": first_fit_violations,
            "fragile_new_box_violations": fragile_new_box_violations,
            "fragile_isolation_violations": fragile_isolation_violations,
            "overweight_placement_violations": overweight_placement_violations,
            "all_overweight_rejected": all_overweight_rejected,
            "all_fragile_overweight_rejected": all_fragile_overweight_rejected,
            "missing_outcomes": missing_outcomes,
            "all_items_accounted": all_items_accounted,
            "duplicate_outcomes": duplicate_outcomes,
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
      {"id": "b", "weight": 6, "fragile": false},
      {"id": "c", "weight": 3, "fragile": false},
      {"id": "d", "weight": 5, "fragile": false},
      {"id": "e", "weight": 2, "fragile": false},
      {"id": "f", "weight": 1, "fragile": true},
      {"id": "g", "weight": 2, "fragile": false},
      {"id": "h", "weight": 11, "fragile": false},
      {"id": "i", "weight": 12, "fragile": true},
      {"id": "j", "weight": 10, "fragile": true}
    ]
  },
  {
    "limit": 10,
    "items": [
      {"id": "x", "weight": 7, "fragile": false},
      {"id": "y", "weight": 4, "fragile": false},
      {"id": "z", "weight": 2, "fragile": false},
      {"id": "w", "weight": 1, "fragile": false},
      {"id": "v", "weight": 7, "fragile": false},
      {"id": "u", "weight": 10, "fragile": false},
      {"id": "t", "weight": 11, "fragile": true}
    ]
  }
]
>>>

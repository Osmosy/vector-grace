<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 4581, "completion_tokens": 7776, "total_tokens": 12357, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 0, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 5841, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00535275, "allowance": 0.00321165, "tokens": {"input": 4581, "output": 7776, "reasoning": 5841, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from src.log import emit


def solve(data: dict) -> dict:
    limit = data["limit"]
    items = data.get("items", [])

    boxes = []
    rejected = []
    seq = 0

    def log_event(event, req, detail):
        nonlocal seq
        seq += 1
        emit(
            "M-APP",
            event,
            f"c-{seq}",
            level="INFO",
            req=req,
            detail=detail,
        )

    def finalize_item(item_id, item_index, outcome, placed, rejected_flag):
        log_event(
            "APP.ITEM_FINALIZED",
            ["REQ-0005"],
            {
                "item_id": item_id,
                "item_index": item_index,
                "outcome": outcome,
                "disposition_count": 1,
                "exactly_one": True,
                "placed_count": 1 if placed else 0,
                "rejected_count": 1 if rejected_flag else 0,
            },
        )

    for item_index, item in enumerate(items):
        item_id = item["id"]
        weight = item["weight"]
        fragile = bool(item.get("fragile", False))

        if weight > limit:
            rejected.append(item_id)
            log_event(
                "APP.ITEM_REJECTED",
                ["REQ-0004", "REQ-0005"],
                {
                    "item_id": item_id,
                    "item_index": item_index,
                    "weight": weight,
                    "limit": limit,
                    "fragile": fragile,
                    "heavier_than_limit": True,
                    "reason": "OVERWEIGHT",
                },
            )
            finalize_item(item_id, item_index, "REJECTED", False, True)
            continue

        if fragile:
            box_index = len(boxes)
            box = {
                "items": [],
                "weight": 0,
                "fragile_reserved": True,
            }
            boxes.append(box)

            log_event(
                "APP.BOX_OPENED",
                ["REQ-0003"],
                {
                    "box_index": box_index,
                    "reason": "FRAGILE",
                    "fragile_reserved": True,
                    "fragile_owner": item_id,
                    "opened_for_item": True,
                    "existing_fit_found": False,
                },
            )

            new_weight = weight
            box["items"].append(item_id)
            box["weight"] = new_weight

            log_event(
                "APP.ITEM_PLACED",
                ["REQ-0001", "REQ-0003", "REQ-0004", "REQ-0005"],
                {
                    "item_id": item_id,
                    "item_index": item_index,
                    "box_index": box_index,
                    "weight": weight,
                    "box_weight_after": new_weight,
                    "limit": limit,
                    "within_limit": new_weight <= limit,
                    "at_limit": new_weight == limit,
                    "heavier_than_limit": weight > limit,
                    "fragile": True,
                    "new_box": True,
                    "fragile_owner": True,
                    "into_fragile_reserved_box": True,
                    "is_fragile_owner": True,
                },
            )
            finalize_item(item_id, item_index, "BOXED", True, False)
            continue

        chosen_index = None
        for box_index, box in enumerate(boxes):
            if box["fragile_reserved"]:
                continue
            if box["weight"] + weight <= limit:
                chosen_index = box_index
                break

        if chosen_index is not None:
            log_event(
                "APP.NORMAL_BOX_SELECTED",
                ["REQ-0002"],
                {
                    "item_id": item_id,
                    "item_index": item_index,
                    "mode": "EXISTING_FIRST_FIT",
                    "existing_fit_found": True,
                    "chosen_box_index": chosen_index,
                    "chosen_is_lowest_order_fit": True,
                    "skipped_fitting_box": False,
                    "rule_ok": True,
                },
            )
            box_index = chosen_index
            new_box = False
        else:
            log_event(
                "APP.NORMAL_BOX_SELECTED",
                ["REQ-0002"],
                {
                    "item_id": item_id,
                    "item_index": item_index,
                    "mode": "NEW_NO_FIT",
                    "existing_fit_found": False,
                    "skipped_fitting_box": False,
                    "rule_ok": True,
                },
            )

            box_index = len(boxes)
            boxes.append(
                {
                    "items": [],
                    "weight": 0,
                    "fragile_reserved": False,
                }
            )
            log_event(
                "APP.BOX_OPENED",
                ["REQ-0002"],
                {
                    "box_index": box_index,
                    "reason": "NORMAL_NO_FIT",
                    "fragile_reserved": False,
                    "opened_for_item": True,
                    "existing_fit_found": False,
                },
            )
            new_box = True

        box = boxes[box_index]
        new_weight = box["weight"] + weight
        box["items"].append(item_id)
        box["weight"] = new_weight

        log_event(
            "APP.ITEM_PLACED",
            ["REQ-0001", "REQ-0002", "REQ-0004", "REQ-0005"],
            {
                "item_id": item_id,
                "item_index": item_index,
                "box_index": box_index,
                "weight": weight,
                "box_weight_after": new_weight,
                "limit": limit,
                "within_limit": new_weight <= limit,
                "at_limit": new_weight == limit,
                "heavier_than_limit": weight > limit,
                "fragile": False,
                "new_box": new_box,
                "fragile_owner": False,
                "into_fragile_reserved_box": bool(box["fragile_reserved"]),
                "is_fragile_owner": False,
            },
        )
        finalize_item(item_id, item_index, "BOXED", True, False)

    for box_index, box in enumerate(boxes):
        log_event(
            "APP.BOX_FINALIZED",
            ["REQ-0001", "REQ-0003"],
            {
                "box_index": box_index,
                "item_count": len(box["items"]),
                "weight": box["weight"],
                "limit": limit,
                "within_limit": box["weight"] <= limit,
                "at_limit": box["weight"] == limit,
                "fragile_reserved": box["fragile_reserved"],
            },
        )

    total_boxed = sum(len(box["items"]) for box in boxes)
    total_rejected = len(rejected)
    total_accounted = total_boxed + total_rejected

    unaccounted_items = max(0, len(items) - total_accounted)
    multi_accounted_items = max(0, total_accounted - len(items))
    all_items_exactly_once = (
        unaccounted_items == 0
        and multi_accounted_items == 0
        and total_accounted == len(items)
    )

    log_event(
        "APP.RUN_COMPLETED",
        ["REQ-0005"],
        {
            "total_items": len(items),
            "boxed_items": total_boxed,
            "rejected_items": total_rejected,
            "all_items_exactly_once": all_items_exactly_once,
            "unaccounted_items": unaccounted_items,
            "multi_accounted_items": multi_accounted_items,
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
      {"id": "a", "weight": 8, "fragile": false},
      {"id": "b", "weight": 7, "fragile": false},
      {"id": "c", "weight": 2, "fragile": false}
    ]
  },
  {
    "limit": 10,
    "items": [
      {"id": "fragile-ok", "weight": 5, "fragile": true},
      {"id": "normal", "weight": 4, "fragile": false}
    ]
  },
  {
    "limit": 10,
    "items": [
      {"id": "heavy-normal", "weight": 11, "fragile": false},
      {"id": "heavy-fragile", "weight": 12, "fragile": true}
    ]
  }
]
>>>

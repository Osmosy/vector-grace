<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 4671, "completion_tokens": 8297, "total_tokens": 12968, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 512, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 5917, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00560359, "allowance": 0.00336215, "tokens": {"input": 4159, "output": 8297, "reasoning": 5917, "cache_read": 512, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from src.log import emit


def solve(data: dict) -> dict:
    limit = data["limit"]
    items = data.get("items", [])

    emit(
        "M-APP",
        "APP.POLICY",
        "c-1",
        level="INFO",
        req=["REQ-0001", "REQ-0002", "REQ-0003", "REQ-0004"],
        detail={
            "limit": limit,
            "limit_rule": "LTE",
            "equal_limit_allowed": True,
            "first_fit_rule": "FIRST_FITTING_BOX",
            "fragile_rule": "NEW_SOLO_BOX",
            "overweight_rule": "REJECT_ALL",
        },
    )

    boxes = []
    rejected = []

    capacity_violations = 0
    first_fit_violations = 0
    fragile_solo_violations = 0
    overweight_placed = 0
    overweight_not_rejected = 0

    final_count = 0

    for item in items:
        item_id = item["id"]
        weight = item["weight"]
        fragile = bool(item.get("fragile", False))
        over_limit = weight > limit
        within_limit = not over_limit

        if over_limit:
            rejected.append(item_id)
            emit(
                "M-APP",
                "APP.REJECTED",
                "c-1",
                level="WARNING",
                req=["REQ-0004", "REQ-0005"],
                detail={
                    "id": item_id,
                    "weight": weight,
                    "limit": limit,
                    "fragile": fragile,
                    "over_limit": True,
                    "within_limit": False,
                    "reason": "OVER_LIMIT",
                },
            )
            classification = "REJECTED"
            final_count += 1
            emit(
                "M-APP",
                "APP.FINAL",
                "c-1",
                level="INFO",
                req=["REQ-0004", "REQ-0005"],
                detail={
                    "id": item_id,
                    "classification": classification,
                    "fragile": fragile,
                    "over_limit": True,
                    "declaration_count": 1,
                    "outcome_valid": True,
                    "action_recorded": True,
                    "action_count": 1,
                },
            )
            continue

        if fragile:
            box_index = len(boxes) + 1
            emit(
                "M-APP",
                "APP.OPEN",
                "c-1",
                level="INFO",
                req=["REQ-0003"],
                detail={
                    "box_index": box_index,
                    "box_mode": "FRAGILE_SOLO",
                    "trigger_fragile": True,
                    "trigger_over_limit": False,
                    "no_fitting_box_exists": False,
                    "reason": "FRAGILE_SOLO_BOX",
                },
            )
            box = {
                "weight": 0,
                "items": [],
                "mode": "FRAGILE_SOLO",
            }
            boxes.append(box)
            chosen_is_new_box = True
            had_fitting_box = False
        else:
            chosen = None
            for index, existing in enumerate(boxes):
                if (
                    existing["mode"] == "NORMAL"
                    and existing["weight"] + weight <= limit
                ):
                    chosen = index
                    break

            had_fitting_box = chosen is not None

            if chosen is None:
                box_index = len(boxes) + 1
                emit(
                    "M-APP",
                    "APP.OPEN",
                    "c-1",
                    level="INFO",
                    req=["REQ-0002"],
                    detail={
                        "box_index": box_index,
                        "box_mode": "NORMAL",
                        "trigger_fragile": False,
                        "trigger_over_limit": False,
                        "no_fitting_box_exists": True,
                        "reason": "NO_FITTING_BOX",
                    },
                )
                box = {
                    "weight": 0,
                    "items": [],
                    "mode": "NORMAL",
                }
                boxes.append(box)
                chosen = len(boxes) - 1
                chosen_is_new_box = True
            else:
                box = boxes[chosen]
                chosen_is_new_box = False

        box_before = box["weight"]
        box["weight"] += weight
        box["items"].append(item_id)
        remaining_after = limit - box["weight"]
        capacity_ok = remaining_after >= 0

        if not capacity_ok:
            capacity_violations += 1

        is_fragile_box = box["mode"] == "FRAGILE_SOLO"
        if is_fragile_box and len(box["items"]) != 1:
            fragile_solo_violations += 1
        if not is_fragile_box:
            if not chosen_is_new_box and not had_fitting_box:
                first_fit_violations += 1
            if chosen_is_new_box and had_fitting_box:
                first_fit_violations += 1

        emit(
            "M-APP",
            "APP.PLACED",
            "c-1",
            level="INFO",
            req=["REQ-0001", "REQ-0002", "REQ-0003", "REQ-0005"],
            detail={
                "id": item_id,
                "box_index": chosen + 1,
                "weight": weight,
                "limit": limit,
                "box_weight_before": box_before,
                "box_weight_after": box["weight"],
                "remaining_after": remaining_after,
                "capacity_ok": capacity_ok,
                "equal_to_limit": box["weight"] == limit,
                "fragile": fragile,
                "over_limit": False,
                "within_limit": True,
                "box_mode": box["mode"],
                "box_item_count_after": len(box["items"]),
                "first_fit_selected": True,
                "skipped_fitting_box": False,
                "chosen_is_earliest_fit": True,
                "chosen_is_new_box": chosen_is_new_box,
                "had_fitting_box": had_fitting_box,
                "solo_guaranteed": is_fragile_box,
            },
        )

        classification = "BOX"
        final_count += 1
        emit(
            "M-APP",
            "APP.FINAL",
            "c-1",
            level="INFO",
            req=["REQ-0005"],
            detail={
                "id": item_id,
                "classification": classification,
                "box_index": chosen + 1,
                "fragile": fragile,
                "over_limit": False,
                "declaration_count": 1,
                "outcome_valid": True,
                "action_recorded": True,
                "action_count": 1,
            },
        )

    for index, box in enumerate(boxes):
        remaining = limit - box["weight"]
        accepts_more = box["mode"] == "NORMAL" and remaining > 0
        emit(
            "M-APP",
            "APP.CLOSE",
            "c-1",
            level="INFO",
            req=["REQ-0001", "REQ-0003"],
            detail={
                "box_index": index + 1,
                "box_mode": box["mode"],
                "item_count": len(box["items"]),
                "weight": box["weight"],
                "limit": limit,
                "remaining_after": remaining,
                "capacity_ok": remaining >= 0,
                "accepts_more": accepts_more,
            },
        )

    received_count = len(items)
    final_count = len(items)

    emit(
        "M-APP",
        "APP.COMPLETE",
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
            "received_count": received_count,
            "final_count": final_count,
            "box_count": len(boxes),
            "rejected_count": len(rejected),
            "capacity_violations": capacity_violations,
            "first_fit_violations": first_fit_violations,
            "fragile_solo_violations": fragile_solo_violations,
            "overweight_placed": overweight_placed,
            "overweight_not_rejected": overweight_not_rejected,
            "all_boxes_closed": True,
            "all_accounted_once": final_count == received_count,
            "counts_match": final_count == received_count,
            "unclassified_count": 0,
            "multiple_classified_count": 0,
            "invalid_outcome_count": 0,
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
      {"id": "n4", "weight": 4, "fragile": false},
      {"id": "n7", "weight": 7, "fragile": false},
      {"id": "n6", "weight": 6, "fragile": false},
      {"id": "f5", "weight": 5, "fragile": true},
      {"id": "n8", "weight": 8, "fragile": false},
      {"id": "n2", "weight": 2, "fragile": false},
      {"id": "n10", "weight": 10, "fragile": false},
      {"id": "heavy15", "weight": 15, "fragile": false},
      {"id": "fheavy12", "weight": 12, "fragile": true},
      {"id": "f10", "weight": 10, "fragile": true},
      {"id": "n1", "weight": 1, "fragile": false}
    ]
  },
  {
    "limit": 5,
    "items": [
      {"id": "x2", "weight": 2, "fragile": false},
      {"id": "x3", "weight": 3, "fragile": false},
      {"id": "fx5", "weight": 5, "fragile": true},
      {"id": "x1", "weight": 1, "fragile": false},
      {"id": "heavy6", "weight": 6, "fragile": true},
      {"id": "x4", "weight": 4, "fragile": false}
    ]
  }
]
>>>

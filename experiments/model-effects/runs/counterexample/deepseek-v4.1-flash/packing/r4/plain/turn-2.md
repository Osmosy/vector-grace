<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 3524, "completion_tokens": 9683, "total_tokens": 13207, "prompt_tokens_details": {"cached_tokens": 512}, "completion_tokens_details": {"reasoning_tokens": 7641}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00626314, "allowance": 0.00375788, "tokens": {"input": 3012, "output": 9683, "reasoning": 7641, "cache_read": 512, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from src.log import emit


def solve(data: dict) -> dict:
    limit = data["limit"]
    items = data.get("items", [])

    boxes = []
    rejected = []
    handled_counts = {}

    box_weight_limit_ok = True
    first_fit_ok = True
    fragile_isolated_ok = True
    overweight_rejected_ok = True

    for item in items:
        item_id = item["id"]
        weight = item["weight"]
        fragile = bool(item.get("fragile", False))
        overweight = weight > limit
        duplicate = handled_counts.get(item_id, 0) > 0

        if overweight:
            rejected.append(item_id)
            disposition = "REJECTED"
            overweight_rejected_ok = overweight_rejected_ok and (disposition == "REJECTED")

            emit(
                "M-APP",
                "APP.ITEM_REJECTED",
                "c-1",
                level="INFO",
                req=["REQ-0004", "REQ-0005"],
                detail={
                    "itemId": item_id,
                    "weight": weight,
                    "limit": limit,
                    "reason": "OVER_LIMIT",
                    "overweight": True,
                    "duplicateDisposition": duplicate,
                },
            )

            emit(
                "M-APP",
                "APP.ITEM_HANDLED",
                "c-1",
                level="INFO",
                req=["REQ-0004", "REQ-0005"],
                detail={
                    "itemId": item_id,
                    "overweight": True,
                    "disposition": disposition,
                    "singleDisposition": not duplicate,
                    "duplicateDisposition": duplicate,
                    "dispositionAllowed": disposition in ("PACKED", "REJECTED"),
                },
            )

            handled_counts[item_id] = handled_counts.get(item_id, 0) + 1
            continue

        if fragile:
            boxes.append(
                {
                    "id": f"B{len(boxes) + 1}",
                    "item_ids": [],
                    "weight": 0,
                    "mode": "FRAGILE_SINGLE",
                }
            )
            box_index = len(boxes) - 1
            box = boxes[box_index]
            box["item_ids"].append(item_id)
            box["weight"] += weight

            opened_new_box = True
            no_fitting_existing_box = False
            first_fit_rule_satisfied = True
            earlier_fit_skipped = False
            box_item_count_after = len(box["item_ids"])
            within_limit = box["weight"] <= limit
            fragile_isolated = (
                box["mode"] == "FRAGILE_SINGLE"
                and box_item_count_after == 1
            )
            packed_into_fragile_box = False

            box_weight_limit_ok = box_weight_limit_ok and within_limit
            fragile_isolated_ok = fragile_isolated_ok and (
                opened_new_box and fragile_isolated
            )
        else:
            selected_index = None
            for index, candidate in enumerate(boxes):
                if candidate["mode"] != "NORMAL":
                    continue
                if candidate["weight"] + weight <= limit:
                    selected_index = index
                    break

            no_fitting_existing_box = selected_index is None
            opened_new_box = no_fitting_existing_box

            if opened_new_box:
                boxes.append(
                    {
                        "id": f"B{len(boxes) + 1}",
                        "item_ids": [],
                        "weight": 0,
                        "mode": "NORMAL",
                    }
                )
                selected_index = len(boxes) - 1

            box = boxes[selected_index]
            earlier_fit_skipped = False
            for earlier in boxes[:selected_index]:
                if earlier["mode"] == "NORMAL" and earlier["weight"] + weight <= limit:
                    earlier_fit_skipped = True
                    break

            box["item_ids"].append(item_id)
            box["weight"] += weight

            first_fit_rule_satisfied = (
                (not opened_new_box and not earlier_fit_skipped)
                or (opened_new_box and no_fitting_existing_box)
            )
            box_item_count_after = len(box["item_ids"])
            within_limit = box["weight"] <= limit
            fragile_isolated = False
            packed_into_fragile_box = box["mode"] == "FRAGILE_SINGLE"

            box_weight_limit_ok = box_weight_limit_ok and within_limit
            first_fit_ok = (
                first_fit_ok
                and first_fit_rule_satisfied
                and not earlier_fit_skipped
            )

        disposition = "PACKED"

        emit(
            "M-APP",
            "APP.ITEM_PLACED",
            "c-1",
            level="INFO",
            req=["REQ-0001", "REQ-0002", "REQ-0003", "REQ-0005"],
            detail={
                "itemId": item_id,
                "boxId": box["id"],
                "weight": weight,
                "boxWeightAfter": box["weight"],
                "limit": limit,
                "withinLimit": within_limit,
                "fragile": fragile,
                "overweight": False,
                "firstFitRuleSatisfied": first_fit_rule_satisfied,
                "earlierFitSkipped": earlier_fit_skipped,
                "openedNewBox": opened_new_box,
                "noFittingExistingBox": no_fitting_existing_box,
                "boxItemCountAfter": box_item_count_after,
                "fragileIsolated": fragile_isolated,
                "packedIntoFragileBox": packed_into_fragile_box,
                "boxMode": box["mode"],
                "duplicateDisposition": duplicate,
            },
        )

        emit(
            "M-APP",
            "APP.ITEM_HANDLED",
            "c-1",
            level="INFO",
            req=["REQ-0005"],
            detail={
                "itemId": item_id,
                "overweight": False,
                "disposition": disposition,
                "singleDisposition": not duplicate,
                "duplicateDisposition": duplicate,
                "dispositionAllowed": disposition in ("PACKED", "REJECTED"),
            },
        )

        handled_counts[item_id] = handled_counts.get(item_id, 0) + 1

    for box in boxes:
        within_limit = box["weight"] <= limit
        box_weight_limit_ok = box_weight_limit_ok and within_limit
        emit(
            "M-APP",
            "APP.BOX_FINALIZED",
            "c-1",
            level="INFO",
            req=["REQ-0001"],
            detail={
                "boxId": box["id"],
                "weight": box["weight"],
                "limit": limit,
                "withinLimit": within_limit,
                "itemCount": len(box["item_ids"]),
                "boxMode": box["mode"],
            },
        )

    exactly_one_disposition_ok = (
        len(handled_counts) == len(items)
        and all(count == 1 for count in handled_counts.values())
    )

    emit(
        "M-APP",
        "APP.RUN_FINALIZED",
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
            "boxWeightLimitOk": box_weight_limit_ok,
            "firstFitOk": first_fit_ok,
            "fragileIsolatedOk": fragile_isolated_ok,
            "overweightRejectedOk": overweight_rejected_ok,
            "exactlyOneDispositionOk": exactly_one_disposition_ok,
        },
    )

    return {
        "boxes": [box["item_ids"] for box in boxes],
        "rejected": rejected,
    }
>>>
<<<FILE scenario.json
[
  {
    "limit": 10,
    "items": [
      {"id": "a", "weight": 10, "fragile": false},
      {"id": "b", "weight": 4, "fragile": false},
      {"id": "c", "weight": 3, "fragile": false},
      {"id": "d", "weight": 2, "fragile": true},
      {"id": "e", "weight": 1, "fragile": false},
      {"id": "f", "weight": 7, "fragile": false},
      {"id": "g", "weight": 11, "fragile": false},
      {"id": "h", "weight": 12, "fragile": true}
    ]
  },
  {
    "limit": 10,
    "items": [
      {"id": "x", "weight": 6, "fragile": false},
      {"id": "y", "weight": 5, "fragile": false},
      {"id": "z", "weight": 3, "fragile": false}
    ]
  }
]
>>>

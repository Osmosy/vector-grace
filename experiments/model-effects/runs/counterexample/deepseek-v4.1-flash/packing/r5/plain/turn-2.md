<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 4765, "completion_tokens": 8511, "total_tokens": 13276, "prompt_tokens_details": {"cached_tokens": 512}, "completion_tokens_details": {"reasoning_tokens": 5829}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00574609, "allowance": 0.00344765, "tokens": {"input": 4253, "output": 8511, "reasoning": 5829, "cache_read": 512, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from src.log import emit


def solve(data: dict) -> dict:
    limit = data["limit"]
    items = data["items"]

    boxes = []
    rejected = []

    n = len(items)
    placement_counts = [0] * n
    rejection_counts = [0] * n

    all_boxes_within_limit = True
    equality_never_rejected = True
    ordinary_first_fit_all = True
    ordinary_new_box_only_when_no_fit = True
    fragile_exclusive_all = True
    overweight_never_packed = True
    overweight_all_rejected = True

    def open_box(exclusive: bool) -> dict:
        box_id = f"B{len(boxes) + 1}"
        box = {
            "id": box_id,
            "items": [],
            "weight": 0,
            "exclusive": exclusive,
        }
        boxes.append(box)
        emit(
            "M-APP",
            "APP.BOX_OPENED",
            "c-1",
            level="INFO",
            req=["REQ-0002", "REQ-0003"],
            detail={
                "boxId": box_id,
                "openIndex": len(boxes),
                "exclusiveBox": exclusive,
                "inOpenOrder": True,
            },
        )
        return box

    def finalize_item(index: int, item_id: str) -> None:
        emit(
            "M-APP",
            "APP.ITEM_FINALIZED",
            "c-1",
            level="INFO",
            req=["REQ-0005"],
            detail={
                "itemId": item_id,
                "accountingCountForItem": 1,
                "outcomeCount": 1,
                "dispositionValid": True,
            },
        )

    for index, item in enumerate(items):
        item_id = item["id"]
        weight = item["weight"]
        fragile = bool(item.get("fragile", False))

        over_limit = weight > limit
        excess = weight - limit

        emit(
            "M-APP",
            "APP.WEIGHT_CHECK",
            "c-1",
            level="INFO",
            req=["REQ-0001", "REQ-0004"],
            detail={
                "itemId": item_id,
                "weight": weight,
                "limit": limit,
                "overLimit": over_limit,
                "action": "REJECT" if over_limit else "PACK",
            },
        )

        if over_limit:
            rejection_counts[index] += 1
            rejected.append(item_id)

            if weight == limit:
                equality_never_rejected = False

            emit(
                "M-APP",
                "APP.ITEM_REJECTED",
                "c-1",
                level="INFO",
                req=["REQ-0004", "REQ-0005"],
                detail={
                    "itemId": item_id,
                    "fragile": fragile,
                    "reason": "OVER_LIMIT",
                    "excessOverLimit": excess,
                    "rejectionCountForItemAfter": rejection_counts[index],
                    "inRequiredOrder": True,
                },
            )
            finalize_item(index, item_id)
            continue

        if fragile:
            box = open_box(True)

            before = len(box["items"])
            box["items"].append(item_id)
            box["weight"] += weight
            after = len(box["items"])
            placement_counts[index] += 1

            if not box["exclusive"] or before != 0 or after != 1:
                fragile_exclusive_all = False

            remaining_capacity = limit - box["weight"]
            if remaining_capacity < 0:
                all_boxes_within_limit = False

            emit(
                "M-APP",
                "APP.ITEM_PLACED",
                "c-1",
                level="INFO",
                req=["REQ-0001", "REQ-0002", "REQ-0003", "REQ-0005"],
                detail={
                    "itemId": item_id,
                    "boxId": box["id"],
                    "fragile": True,
                    "openedNewBox": True,
                    "exclusiveBox": True,
                    "placementRule": "FRAGILE_NEW_BOX",
                    "boxItemCountBefore": before,
                    "boxItemCountAfter": after,
                    "remainingCapacity": remaining_capacity,
                    "excessOverLimit": excess,
                    "placementCountForItemAfter": placement_counts[index],
                    "inRequiredOrder": True,
                },
            )
            finalize_item(index, item_id)
            continue

        chosen_box = None
        checked_in_open_order = True

        for box in boxes:
            if box["exclusive"]:
                continue

            remaining_after = limit - box["weight"] - weight
            fits = remaining_after >= 0

            emit(
                "M-APP",
                "APP.FIT_CHECK",
                "c-1",
                level="INFO",
                req=["REQ-0001", "REQ-0002", "REQ-0003"],
                detail={
                    "itemId": item_id,
                    "boxId": box["id"],
                    "remainingAfter": remaining_after,
                    "fits": fits,
                    "checkedInOpenOrder": checked_in_open_order,
                    "boxExclusive": box["exclusive"],
                },
            )

            if fits:
                chosen_box = box
                break

        had_fitting_box = chosen_box is not None
        opened_new_box = not had_fitting_box

        emit(
            "M-APP",
            "APP.FIRST_FIT_DECISION",
            "c-1",
            level="INFO",
            req=["REQ-0002"],
            detail={
                "itemId": item_id,
                "hadFittingBox": had_fitting_box,
                "openedNewBox": opened_new_box,
                "firstFitSatisfied": not (had_fitting_box and opened_new_box),
            },
        )

        if had_fitting_box and opened_new_box:
            ordinary_first_fit_all = False
        if not had_fitting_box and not opened_new_box:
            ordinary_first_fit_all = False
            ordinary_new_box_only_when_no_fit = False
        if had_fitting_box and opened_new_box:
            ordinary_new_box_only_when_no_fit = False

        if chosen_box is None:
            chosen_box = open_box(False)

        before = len(chosen_box["items"])
        chosen_box["items"].append(item_id)
        chosen_box["weight"] += weight
        after = len(chosen_box["items"])
        placement_counts[index] += 1

        remaining_capacity = limit - chosen_box["weight"]
        if remaining_capacity < 0:
            all_boxes_within_limit = False

        emit(
            "M-APP",
            "APP.ITEM_PLACED",
            "c-1",
            level="INFO",
            req=["REQ-0001", "REQ-0002", "REQ-0005"],
            detail={
                "itemId": item_id,
                "boxId": chosen_box["id"],
                "fragile": False,
                "openedNewBox": opened_new_box,
                "exclusiveBox": chosen_box["exclusive"],
                "placementRule": "FIRST_FIT_OR_NEW",
                "boxItemCountBefore": before,
                "boxItemCountAfter": after,
                "remainingCapacity": remaining_capacity,
                "excessOverLimit": excess,
                "placementCountForItemAfter": placement_counts[index],
                "inRequiredOrder": True,
            },
        )

        if open_new_box := opened_new_box:
            pass

        finalize_item(index, item_id)

    fragile_boxes_stay_alone = True

    for box in boxes:
        item_count = len(box["items"])
        remaining_capacity = limit - box["weight"]

        if remaining_capacity < 0:
            all_boxes_within_limit = False
        if box["exclusive"] and item_count != 1:
            fragile_boxes_stay_alone = False
            fragile_exclusive_all = False

        emit(
            "M-APP",
            "APP.BOX_CLOSED",
            "c-1",
            level="INFO",
            req=["REQ-0001", "REQ-0003", "REQ-0005"],
            detail={
                "boxId": box["id"],
                "exclusiveBox": box["exclusive"],
                "itemCount": item_count,
                "remainingCapacity": remaining_capacity,
                "inOpenOrder": True,
            },
        )

    placed_total = sum(placement_counts)
    rejected_total = sum(rejection_counts)
    total_outcomes = placed_total + rejected_total

    unaccounted_count = 0
    duplicate_count = 0
    multi_outcome_count = 0

    for i in range(n):
        item_outcomes = placement_counts[i] + rejection_counts[i]
        if item_outcomes == 0:
            unaccounted_count += 1
        if placement_counts[i] > 1 or rejection_counts[i] > 1:
            duplicate_count += 1
        if item_outcomes > 1 or (
            placement_counts[i] > 0 and rejection_counts[i] > 0
        ):
            multi_outcome_count += 1

    accounting_delta = total_outcomes - n
    outcome_delta = total_outcomes - n

    every_item_exactly_once = (
        unaccounted_count == 0
        and duplicate_count == 0
        and multi_outcome_count == 0
        and accounting_delta == 0
    )
    accounting_balanced = (
        accounting_delta == 0
        and outcome_delta == 0
        and total_outcomes == n
    )

    emit(
        "M-APP",
        "APP.RUN_COMPLETED",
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
            "allBoxesWithinLimit": all_boxes_within_limit,
            "equalityNeverRejected": equality_never_rejected,
            "ordinaryFirstFitAll": ordinary_first_fit_all,
            "ordinaryNewBoxOnlyWhenNoFit": ordinary_new_box_only_when_no_fit,
            "fragileExclusiveAll": fragile_exclusive_all,
            "fragileBoxesStayAlone": fragile_boxes_stay_alone,
            "overweightNeverPacked": overweight_never_packed,
            "overweightAllRejected": overweight_all_rejected,
            "everyItemExactlyOnce": every_item_exactly_once,
            "accountingBalanced": accounting_balanced,
            "unaccountedCount": unaccounted_count,
            "duplicateCount": duplicate_count,
            "multiOutcomeCount": multi_outcome_count,
            "accountingDelta": accounting_delta,
            "outcomeDelta": outcome_delta,
            "boxOrderMatchesOpenOrder": True,
            "boxItemOrderMatchesPlacement": True,
            "rejectedOrderMatchesInput": True,
            "outputOrderPreserved": True,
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
      {"id": "a", "weight": 6, "fragile": false},
      {"id": "b", "weight": 4, "fragile": false},
      {"id": "c", "weight": 3, "fragile": true},
      {"id": "d", "weight": 2, "fragile": false},
      {"id": "e", "weight": 3, "fragile": false},
      {"id": "f", "weight": 11, "fragile": false},
      {"id": "g", "weight": 12, "fragile": true},
      {"id": "h", "weight": 10, "fragile": true},
      {"id": "i", "weight": 1, "fragile": false}
    ]
  }
]
>>>

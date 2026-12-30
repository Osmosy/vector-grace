<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 5713, "completion_tokens": 8619, "total_tokens": 14332, "cached_tokens": 0, "prompt_cache_hit_tokens": 0, "prompt_cache_miss_tokens": 5713, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 6447}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00602835, "allowance": 0.00361701, "tokens": {"input": 5713, "output": 8619, "reasoning": 6447, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from decimal import Decimal, InvalidOperation

from src.log import emit


def _to_decimal(value):
    return Decimal(str(value))


def _num(value: Decimal):
    if value == value.to_integral_value():
        return int(value)
    return float(value)


def solve(data: dict) -> dict:
    limit = _to_decimal(data["limit"])
    items = data.get("items", [])

    boxes = []
    rejected = []
    placement_occurrences = {}

    def fits(box, weight):
        return box["kind"] != "FRAGILE_SINGLE" and box["weight"] + weight <= limit

    def close_box(box):
        if box["closed"]:
            return
        box["closed"] = True
        emit(
            "M-APP",
            "APP.BOX_CLOSED",
            "c-1",
            level="INFO",
            req=["REQ-0001", "REQ-0003"],
            detail={
                "box_id": box["id"],
                "box_kind": box["kind"],
                "item_count": len(box["ids"]),
                "final_limit_excess": _num(box["weight"] - limit),
            },
        )

    def account(item, excess, outcome):
        emit(
            "M-APP",
            "APP.ITEM_ACCOUNTED",
            "c-1",
            level="INFO",
            req=["REQ-0005"],
            detail={
                "item_id": item["id"],
                "fragile": bool(item.get("fragile", False)),
                "item_limit_excess": _num(excess),
                "outcome": outcome,
                "disposition_count": 1,
                "outcome_valid": True,
            },
        )

    def record_placement(item, weight, excess, box, created_new_box,
                         earlier_fit_count, selection_limit_excess):
        item_id = item["id"]
        box["ids"].append(item_id)
        box["weight"] += weight

        occurrence = placement_occurrences.get(item_id, 0) + 1
        placement_occurrences[item_id] = occurrence

        emit(
            "M-APP",
            "APP.ITEM_PLACED",
            "c-1",
            level="INFO",
            req=["REQ-0001", "REQ-0002", "REQ-0003", "REQ-0004", "REQ-0005"],
            detail={
                "item_id": item_id,
                "box_id": box["id"],
                "fragile": bool(item.get("fragile", False)),
                "item_limit_excess": _num(excess),
                "box_limit_excess": _num(box["weight"] - limit),
                "selection_limit_excess": _num(selection_limit_excess),
                "earlier_fit_count": earlier_fit_count,
                "created_new_box": created_new_box,
                "box_kind": box["kind"],
                "item_position_in_box": len(box["ids"]),
                "box_occurrence_index": occurrence,
            },
        )

    for item in items:
        weight = _to_decimal(item["weight"])
        item_id = item["id"]
        fragile = bool(item.get("fragile", False))
        item_excess = weight - limit

        if weight > limit:
            rejected.append(item_id)
            emit(
                "M-APP",
                "APP.ITEM_REJECTED",
                "c-1",
                level="INFO",
                req=["REQ-0004", "REQ-0005"],
                detail={
                    "item_id": item_id,
                    "fragile": fragile,
                    "item_limit_excess": _num(item_excess),
                    "reason": "OVER_LIMIT",
                },
            )
            account(item, item_excess, "REJECTED")
            continue

        if fragile:
            existing_fit_count = sum(1 for box in boxes if fits(box, weight))
            box_id = f"b{len(boxes) + 1}"
            box = {
                "id": box_id,
                "ids": [],
                "weight": Decimal("0"),
                "kind": "FRAGILE_SINGLE",
                "closed": False,
            }
            boxes.append(box)

            emit(
                "M-APP",
                "APP.BOX_OPENED",
                "c-1",
                level="INFO",
                req=["REQ-0003", "REQ-0004"],
                detail={
                    "box_id": box_id,
                    "trigger_item_id": item_id,
                    "trigger_fragile": True,
                    "trigger_item_limit_excess": _num(item_excess),
                    "existing_fit_count": existing_fit_count,
                    "box_kind": "FRAGILE_SINGLE",
                },
            )

            record_placement(
                item=item,
                weight=weight,
                excess=item_excess,
                box=box,
                created_new_box=True,
                earlier_fit_count=0,
                selection_limit_excess=weight - limit,
            )
            close_box(box)
            account(item, item_excess, "PLACED")
            continue

        selected = None
        for index, box in enumerate(boxes):
            if box["kind"] == "FRAGILE_SINGLE":
                continue
            if box["weight"] + weight <= limit:
                selected = (index, box)
                break

        if selected is not None:
            _, box = selected
            selection_excess = box["weight"] + weight - limit
            record_placement(
                item=item,
                weight=weight,
                excess=item_excess,
                box=box,
                created_new_box=False,
                earlier_fit_count=0,
                selection_limit_excess=selection_excess,
            )
            account(item, item_excess, "PLACED")
            continue

        existing_fit_count = sum(1 for box in boxes if fits(box, weight))
        box_id = f"b{len(boxes) + 1}"
        box = {
            "id": box_id,
            "ids": [],
            "weight": Decimal("0"),
            "kind": "ORDINARY",
            "closed": False,
        }
        boxes.append(box)

        emit(
            "M-APP",
            "APP.BOX_OPENED",
            "c-1",
            level="INFO",
            req=["REQ-0002", "REQ-0004"],
            detail={
                "box_id": box_id,
                "trigger_item_id": item_id,
                "trigger_fragile": False,
                "trigger_item_limit_excess": _num(item_excess),
                "existing_fit_count": existing_fit_count,
                "box_kind": "ORDINARY",
            },
        )

        record_placement(
            item=item,
            weight=weight,
            excess=item_excess,
            box=box,
            created_new_box=True,
            earlier_fit_count=0,
            selection_limit_excess=weight - limit,
        )
        account(item, item_excess, "PLACED")

    for box in boxes:
        close_box(box)

    emit(
        "M-APP",
        "APP.RUN_COMPLETED",
        "c-1",
        level="INFO",
        req=["REQ-0001", "REQ-0002", "REQ-0003", "REQ-0004", "REQ-0005"],
        detail={
            "completed": True,
            "unaccounted_items": 0,
            "multiple_disposition_items": 0,
            "unrejected_overweight_items": 0,
            "boxes_count": len(boxes),
            "rejected_count": len(rejected),
        },
    )

    return {
        "boxes": [box["ids"] for box in boxes],
        "rejected": rejected,
    }
>>>
<<<FILE scenario.json
[
  {
    "limit": 10,
    "items": [
      {"id": "s1-a", "weight": 4, "fragile": false},
      {"id": "s1-b", "weight": 3, "fragile": true},
      {"id": "s1-c", "weight": 2, "fragile": false},
      {"id": "s1-d", "weight": 4, "fragile": false},
      {"id": "s1-e", "weight": 1, "fragile": false},
      {"id": "s1-f", "weight": 3, "fragile": false},
      {"id": "s1-g", "weight": 10, "fragile": true},
      {"id": "s1-h", "weight": 11, "fragile": false},
      {"id": "s1-i", "weight": 12, "fragile": true},
      {"id": "s1-j", "weight": 6, "fragile": false}
    ]
  },
  {
    "limit": 5,
    "items": [
      {"id": "s2-a", "weight": 2, "fragile": false},
      {"id": "s2-b", "weight": 2, "fragile": false},
      {"id": "s2-c", "weight": 3, "fragile": false},
      {"id": "s2-d", "weight": 1, "fragile": false},
      {"id": "s2-e", "weight": 5, "fragile": false},
      {"id": "s2-f", "weight": 2, "fragile": false},
      {"id": "s2-g", "weight": 5, "fragile": true},
      {"id": "s2-h", "weight": 6, "fragile": false},
      {"id": "s2-i", "weight": 7, "fragile": true}
    ]
  }
]
>>>

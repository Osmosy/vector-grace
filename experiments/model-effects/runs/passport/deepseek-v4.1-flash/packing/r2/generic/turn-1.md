<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 443, "completion_tokens": 591, "total_tokens": 1034, "prompt_tokens_details": {"cached_tokens": 256}, "completion_tokens_details": {"reasoning_tokens": 329}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00038342, "allowance": 0.00023005, "tokens": {"input": 187, "output": 591, "reasoning": 329, "cache_read": 256, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from typing import Any, Dict, List


def solve(data: dict) -> dict:
    limit = data.get("limit")
    items = data.get("items", [])

    boxes: List[List[Any]] = []
    box_weights: List[float] = []
    sealed: List[bool] = []
    rejected: List[Any] = []

    for item in items:
        item_id = item.get("id")
        weight = item.get("weight")
        fragile = bool(item.get("fragile", False))

        if weight > limit:
            rejected.append(item_id)
            continue

        if fragile:
            boxes.append([item_id])
            box_weights.append(weight)
            sealed.append(True)
            continue

        placed = False
        for index, box_weight in enumerate(box_weights):
            if sealed[index]:
                continue
            if box_weight + weight <= limit:
                boxes[index].append(item_id)
                box_weights[index] += weight
                placed = True
                break

        if not placed:
            boxes.append([item_id])
            box_weights.append(weight)
            sealed.append(False)

    return {"boxes": boxes, "rejected": rejected}
>>>

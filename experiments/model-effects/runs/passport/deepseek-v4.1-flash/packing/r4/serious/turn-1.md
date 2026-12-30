<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 528, "completion_tokens": 1056, "total_tokens": 1584, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 788}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0007128, "allowance": 0.00042768, "tokens": {"input": 528, "output": 1056, "reasoning": 788, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from decimal import Decimal


def _to_decimal(value) -> Decimal:
    return Decimal(str(value))


def solve(data: dict) -> dict:
    limit = _to_decimal(data["limit"])
    items = data["items"]

    boxes = []
    box_weights = []
    closed_boxes = []
    rejected = []

    for item in items:
        item_id = item["id"]
        weight = _to_decimal(item["weight"])
        fragile = bool(item.get("fragile", False))

        if weight > limit:
            rejected.append(item_id)
            continue

        if fragile:
            boxes.append([item_id])
            box_weights.append(weight)
            closed_boxes.append(True)
            continue

        placed = False
        for index in range(len(boxes)):
            if closed_boxes[index]:
                continue
            if box_weights[index] + weight <= limit:
                boxes[index].append(item_id)
                box_weights[index] += weight
                placed = True
                break

        if not placed:
            boxes.append([item_id])
            box_weights.append(weight)
            closed_boxes.append(False)

    return {
        "boxes": boxes,
        "rejected": rejected,
    }
>>>

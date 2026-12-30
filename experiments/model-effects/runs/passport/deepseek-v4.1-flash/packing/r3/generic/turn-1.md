<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 443, "completion_tokens": 2509, "total_tokens": 2952, "prompt_tokens_details": {"cached_tokens": 256}, "completion_tokens_details": {"reasoning_tokens": 2282}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00153422, "allowance": 0.00092053, "tokens": {"input": 187, "output": 2509, "reasoning": 2282, "cache_read": 256, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from decimal import Decimal


def solve(data: dict) -> dict:
    limit = Decimal(str(data["limit"]))
    items = data.get("items") or []

    boxes = []
    loads = []
    sealed = []
    rejected = []

    for item in items:
        item_id = item["id"]
        weight = Decimal(str(item["weight"]))
        fragile = bool(item.get("fragile", False))

        if weight > limit:
            rejected.append(item_id)
            continue

        if fragile:
            boxes.append([item_id])
            loads.append(weight)
            sealed.append(True)
            continue

        placed = False
        for index in range(len(boxes)):
            if not sealed[index] and loads[index] + weight <= limit:
                boxes[index].append(item_id)
                loads[index] += weight
                placed = True
                break

        if not placed:
            boxes.append([item_id])
            loads.append(weight)
            sealed.append(False)

    return {"boxes": boxes, "rejected": rejected}
>>>

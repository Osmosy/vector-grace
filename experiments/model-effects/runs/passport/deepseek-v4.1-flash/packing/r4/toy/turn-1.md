<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 513, "completion_tokens": 512, "total_tokens": 1025, "prompt_tokens_details": {"cached_tokens": 256}, "completion_tokens_details": {"reasoning_tokens": 300}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00034652, "allowance": 0.00020791, "tokens": {"input": 257, "output": 512, "reasoning": 300, "cache_read": 256, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
def solve(data: dict) -> dict:
    limit = data["limit"]
    boxes = []
    box_weights = []
    sealed = []
    rejected = []

    for item in data["items"]:
        item_id = item["id"]
        weight = item["weight"]

        if weight > limit:
            rejected.append(item_id)
            continue

        if item.get("fragile", False):
            boxes.append([item_id])
            box_weights.append(weight)
            sealed.append(True)
            continue

        placed = False
        for i, box in enumerate(boxes):
            if not sealed[i] and box_weights[i] + weight <= limit:
                box.append(item_id)
                box_weights[i] += weight
                placed = True
                break

        if not placed:
            boxes.append([item_id])
            box_weights.append(weight)
            sealed.append(False)

    return {"boxes": boxes, "rejected": rejected}
>>>

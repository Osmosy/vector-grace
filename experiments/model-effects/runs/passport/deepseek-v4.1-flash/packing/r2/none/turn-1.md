<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 414, "completion_tokens": 608, "total_tokens": 1022, "prompt_tokens_details": {"cached_tokens": 256}, "completion_tokens_details": {"reasoning_tokens": 368}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00038927, "allowance": 0.00023356, "tokens": {"input": 158, "output": 608, "reasoning": 368, "cache_read": 256, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
def solve(data: dict) -> dict:
    limit = data.get("limit", 0)
    items = data.get("items", [])

    boxes = []
    box_weights = []
    sealed_boxes = set()
    rejected = []

    for item in items:
        item_id = item["id"]
        weight = item["weight"]
        fragile = item.get("fragile", False)

        if weight > limit:
            rejected.append(item_id)
            continue

        if fragile:
            boxes.append([item_id])
            box_weights.append(weight)
            sealed_boxes.add(len(boxes) - 1)
            continue

        placed = False
        for index in range(len(boxes)):
            if index in sealed_boxes:
                continue
            if box_weights[index] + weight <= limit:
                boxes[index].append(item_id)
                box_weights[index] += weight
                placed = True
                break

        if not placed:
            boxes.append([item_id])
            box_weights.append(weight)

    return {"boxes": boxes, "rejected": rejected}
>>>

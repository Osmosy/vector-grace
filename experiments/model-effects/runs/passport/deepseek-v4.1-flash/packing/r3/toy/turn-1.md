<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 513, "completion_tokens": 410, "total_tokens": 923, "prompt_tokens_details": {"cached_tokens": 256}, "completion_tokens_details": {"reasoning_tokens": 210}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00028532, "allowance": 0.00017119, "tokens": {"input": 257, "output": 410, "reasoning": 210, "cache_read": 256, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
def solve(data: dict) -> dict:
    limit = data["limit"]
    items = data["items"]

    boxes = []
    weights = []
    sealed = []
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
            weights.append(weight)
            sealed.append(True)
            continue

        for index in range(len(boxes)):
            if not sealed[index] and weights[index] + weight <= limit:
                boxes[index].append(item_id)
                weights[index] += weight
                break
        else:
            boxes.append([item_id])
            weights.append(weight)
            sealed.append(False)

    return {"boxes": boxes, "rejected": rejected}
>>>

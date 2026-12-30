<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 528, "completion_tokens": 785, "total_tokens": 1313, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 531}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0005502, "allowance": 0.00033012, "tokens": {"input": 528, "output": 785, "reasoning": 531, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
def solve(data: dict) -> dict:
    limit = data["limit"]
    items = data.get("items", [])

    boxes = []
    box_weights = []
    closed_boxes = set()
    rejected = []

    for item in items:
        item_id = item["id"]
        weight = item["weight"]
        fragile = item.get("fragile", False)

        if weight > limit:
            rejected.append(item_id)
            continue

        if fragile:
            box_index = len(boxes)
            boxes.append([item_id])
            box_weights.append(weight)
            closed_boxes.add(box_index)
            continue

        target_box = None
        for box_index, current_weight in enumerate(box_weights):
            if box_index in closed_boxes:
                continue
            if current_weight + weight <= limit:
                target_box = box_index
                break

        if target_box is None:
            boxes.append([item_id])
            box_weights.append(weight)
        else:
            boxes[target_box].append(item_id)
            box_weights[target_box] += weight

    return {"boxes": boxes, "rejected": rejected}
>>>

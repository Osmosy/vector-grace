<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 513, "completion_tokens": 527, "total_tokens": 1040, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 384, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 293, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0003367, "allowance": 0.00020202, "tokens": {"input": 129, "output": 527, "reasoning": 293, "cache_read": 384, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
def solve(data: dict) -> dict:
    limit = data["limit"]
    items = data["items"]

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
            boxes.append([item_id])
            box_weights.append(weight)
            closed_boxes.add(len(boxes) - 1)
            continue

        placed = False
        for index in range(len(boxes)):
            if index in closed_boxes:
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

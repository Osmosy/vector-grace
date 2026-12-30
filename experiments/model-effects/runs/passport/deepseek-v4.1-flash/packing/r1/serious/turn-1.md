<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 528, "completion_tokens": 724, "total_tokens": 1252, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 0, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 494, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0005136, "allowance": 0.00030816, "tokens": {"input": 528, "output": 724, "reasoning": 494, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
def solve(data: dict) -> dict:
    limit = data["limit"]
    items = data.get("items", [])

    boxes = []
    box_weights = []
    sealed_boxes = []
    rejected = []

    for item in items:
        item_id = item["id"]
        weight = item["weight"]

        if weight > limit:
            rejected.append(item_id)
            continue

        if item.get("fragile", False):
            boxes.append([item_id])
            box_weights.append(weight)
            sealed_boxes.append(True)
            continue

        placed = False
        for index, box in enumerate(boxes):
            if sealed_boxes[index]:
                continue
            if box_weights[index] + weight <= limit:
                box.append(item_id)
                box_weights[index] += weight
                placed = True
                break

        if not placed:
            boxes.append([item_id])
            box_weights.append(weight)
            sealed_boxes.append(False)

    return {"boxes": boxes, "rejected": rejected}
>>>

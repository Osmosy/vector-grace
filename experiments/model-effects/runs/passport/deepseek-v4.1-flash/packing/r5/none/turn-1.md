<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 414, "completion_tokens": 557, "total_tokens": 971, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 256, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 312, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00035867, "allowance": 0.0002152, "tokens": {"input": 158, "output": 557, "reasoning": 312, "cache_read": 256, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
def solve(data: dict) -> dict:
    limit = data["limit"]
    items = data["items"]

    boxes = []
    box_weights = []
    boxes_accept_items = []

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
            boxes_accept_items.append(False)
            continue

        placed = False

        for index in range(len(boxes)):
            if (
                boxes_accept_items[index]
                and box_weights[index] + weight <= limit
            ):
                boxes[index].append(item_id)
                box_weights[index] += weight
                placed = True
                break

        if not placed:
            boxes.append([item_id])
            box_weights.append(weight)
            boxes_accept_items.append(True)

    return {
        "boxes": boxes,
        "rejected": rejected,
    }
>>>


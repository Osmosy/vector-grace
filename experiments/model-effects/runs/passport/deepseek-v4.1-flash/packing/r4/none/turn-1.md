<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 414, "completion_tokens": 481, "total_tokens": 895, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 0, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 272, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0003507, "allowance": 0.00021042, "tokens": {"input": 414, "output": 481, "reasoning": 272, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
def solve(data: dict) -> dict:
    limit = data["limit"]
    boxes = []
    weights = []
    sealed = []
    rejected = []

    for item in data.get("items", []):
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

        placed = False
        for i, box in enumerate(boxes):
            if not sealed[i] and weights[i] + weight <= limit:
                box.append(item_id)
                weights[i] += weight
                placed = True
                break

        if not placed:
            boxes.append([item_id])
            weights.append(weight)
            sealed.append(False)

    return {"boxes": boxes, "rejected": rejected}
>>>

<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 443, "completion_tokens": 912, "total_tokens": 1355, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 256, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 669, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00057602, "allowance": 0.00034561, "tokens": {"input": 187, "output": 912, "reasoning": 669, "cache_read": 256, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from typing import Any


def solve(data: dict[str, Any]) -> dict[str, list]:
    limit = data["limit"]
    items = data.get("items", [])

    boxes: list[list[str]] = []
    box_weights: list[Any] = []
    sealed: list[bool] = []
    rejected: list[str] = []

    for item in items:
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

        for index, current_weight in enumerate(box_weights):
            if not sealed[index] and current_weight + weight <= limit:
                boxes[index].append(item_id)
                box_weights[index] = current_weight + weight
                break
        else:
            boxes.append([item_id])
            box_weights.append(weight)
            sealed.append(False)

    return {"boxes": boxes, "rejected": rejected}
>>>

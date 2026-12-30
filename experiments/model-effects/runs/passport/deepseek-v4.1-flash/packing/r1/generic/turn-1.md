<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 443, "completion_tokens": 3213, "total_tokens": 3656, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 0, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 2914, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00199425, "allowance": 0.00119655, "tokens": {"input": 443, "output": 3213, "reasoning": 2914, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from fractions import Fraction
from typing import Any


def _to_weight(value: Any) -> Fraction:
    """Convert a numeric weight to an exact rational value."""
    if isinstance(value, Fraction):
        return value
    if isinstance(value, int):
        return Fraction(value)
    return Fraction(str(value))


def solve(data: dict) -> dict:
    limit = _to_weight(data["limit"])
    items = data.get("items") or []

    boxes: list[list[Any]] = []
    box_weights: list[Fraction] = []
    sealed: list[bool] = []
    rejected: list[Any] = []

    for item in items:
        item_id = item["id"]
        weight = _to_weight(item["weight"])

        if weight > limit:
            rejected.append(item_id)
            continue

        if item.get("fragile", False):
            boxes.append([item_id])
            box_weights.append(weight)
            sealed.append(True)
            continue

        for index in range(len(boxes)):
            if not sealed[index] and box_weights[index] + weight <= limit:
                boxes[index].append(item_id)
                box_weights[index] += weight
                break
        else:
            boxes.append([item_id])
            box_weights.append(weight)
            sealed.append(False)

    return {"boxes": boxes, "rejected": rejected}
>>>

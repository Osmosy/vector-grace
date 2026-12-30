<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 528, "completion_tokens": 1769, "total_tokens": 2297, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 0, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 1552, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0011406, "allowance": 0.00068436, "tokens": {"input": 528, "output": 1769, "reasoning": 1552, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from fractions import Fraction


def solve(data: dict) -> dict:
    limit = Fraction(str(data["limit"]))
    boxes = []
    loads = []
    locked = []
    rejected = []

    for item in data["items"]:
        item_id = item["id"]
        weight = Fraction(str(item["weight"]))

        if weight > limit:
            rejected.append(item_id)
            continue

        if item["fragile"]:
            boxes.append([item_id])
            loads.append(weight)
            locked.append(True)
            continue

        placed = False
        for index in range(len(boxes)):
            if (
                not locked[index]
                and loads[index] + weight <= limit
            ):
                boxes[index].append(item_id)
                loads[index] += weight
                placed = True
                break

        if not placed:
            boxes.append([item_id])
            loads.append(weight)
            locked.append(False)

    return {"boxes": boxes, "rejected": rejected}
>>>

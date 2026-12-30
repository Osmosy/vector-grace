<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 528, "completion_tokens": 1295, "total_tokens": 1823, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 1065}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0008562, "allowance": 0.00051372, "tokens": {"input": 528, "output": 1295, "reasoning": 1065, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from decimal import Decimal


def solve(data: dict) -> dict:
    limit = Decimal(str(data["limit"]))
    boxes = []
    rejected = []

    for item in data["items"]:
        item_id = item["id"]
        weight = Decimal(str(item["weight"]))
        fragile = bool(item.get("fragile", False))

        if weight > limit:
            rejected.append(item_id)
            continue

        if fragile:
            boxes.append({
                "items": [item_id],
                "weight": weight,
                "sealed": True,
            })
            continue

        for box in boxes:
            if not box["sealed"] and box["weight"] + weight <= limit:
                box["items"].append(item_id)
                box["weight"] += weight
                break
        else:
            boxes.append({
                "items": [item_id],
                "weight": weight,
                "sealed": False,
            })

    return {
        "boxes": [box["items"] for box in boxes],
        "rejected": rejected,
    }
>>>

<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 443, "completion_tokens": 196, "total_tokens": 639, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00016445, "allowance": 0.00016445, "tokens": {"input": 443, "output": 196, "reasoning": 0, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
def solve(data: dict) -> dict:
    limit = data["limit"]
    boxes = []
    rejected = []

    for item in data["items"]:
        weight = item["weight"]
        if weight > limit:
            rejected.append(item["id"])
            continue

        if item.get("fragile"):
            boxes.append([item["id"]])
            continue

        placed = False
        for box in boxes:
            if sum(data_by_id(item_id, data["items"]) for item_id in box) + weight <= limit:
                box.append(item["id"])
                placed = True
                break
        if not placed:
            boxes.append([item["id"]])

    return {"boxes": boxes, "rejected": rejected}


def data_by_id(item_id, items):
    for it in items:
        if it["id"] == item_id:
            return it["weight"]
    return 0
>>>

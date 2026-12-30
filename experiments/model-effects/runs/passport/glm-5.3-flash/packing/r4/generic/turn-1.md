<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 382, "completion_tokens": 444, "total_tokens": 826, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0002793, "allowance": 0.0002793, "tokens": {"input": 382, "output": 444, "reasoning": 0, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
def solve(data: dict) -> dict:
    limit = data.get("limit", 0)
    boxes = []
    rejected = []

    for item in data.get("items", []):
        item_id = item.get("id")
        weight = item.get("weight", 0)
        fragile = bool(item.get("fragile", False))

        if weight > limit:
            rejected.append(item_id)
            continue

        if fragile:
            boxes.append([item_id])
            continue

        placed = False
        for box in boxes:
            if sum(item.get("weight", 0) for item in box_items(box, data)) + weight <= limit:
                box.append(item_id)
                placed = True
                break
        if not placed:
            boxes.append([item_id])

    return {"boxes": boxes, "rejected": rejected}


def box_items(box, data):
    weights = {item["id"]: item.get("weight", 0) for item in data.get("items", [])}
    return [{"id": i, "weight": weights.get(i, 0)} for i in box]
>>>
<<<FILE src/app.py
def solve(data: dict) -> dict:
    limit = data["limit"]
    boxes = []          # список [суммарный_вес, [id...]]
    rejected = []

    for item in data["items"]:
        item_id = item["id"]
        weight = item["weight"]
        fragile = item.get("fragile", False)

        if weight > limit:
            rejected.append(item_id)
            continue

        if fragile:
            boxes.append([weight, [item_id]])
            continue

        placed = False
        for box in boxes:
            box_weight, box_items = box
            if not box_items or box_weight + weight <= limit:
                box[0] += weight
                box[1].append(item_id)
                placed = True
                break
        if not placed:
            boxes.append([weight, [item_id]])

    return {"boxes": [items for _, items in boxes], "rejected": rejected}
>>>

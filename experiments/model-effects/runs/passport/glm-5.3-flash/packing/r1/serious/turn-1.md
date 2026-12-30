<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 459, "completion_tokens": 285, "total_tokens": 744, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 22}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00021135, "allowance": 0.00021135, "tokens": {"input": 459, "output": 285, "reasoning": 22, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
```python
# src/app.py

def solve(data: dict) -> dict:
    limit = data["limit"]
    boxes = []          # each: {"ids": [...], "weight": int, "fragile": bool}
    result_boxes = []
    rejected = []

    for item in data["items"]:
        item_id = item["id"]
        weight = item["weight"]
        fragile = item.get("fragile", False)

        if weight > limit:
            rejected.append(item_id)
            continue

        if fragile:
            result_boxes.append([item_id])
            boxes.append({"ids": [item_id], "weight": weight, "fragile": True})
            continue

        placed = False
        for box, ids in zip(boxes, result_boxes):
            if box["fragile"]:
                continue
            if box["weight"] + weight <= limit:
                ids.append(item_id)
                box["weight"] += weight
                box["ids"].append(item_id)
                placed = True
                break

        if not placed:
            result_boxes.append([item_id])
            boxes.append({"ids": [item_id], "weight": weight, "fragile": False})

    return {"boxes": result_boxes, "rejected": rejected}
```


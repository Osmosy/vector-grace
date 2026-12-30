<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 382, "completion_tokens": 540, "total_tokens": 922, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0003273, "allowance": 0.0003273, "tokens": {"input": 382, "output": 540, "reasoning": 0, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
def solve(data: dict) -> dict:
    limit = data["limit"]
    boxes = []
    rejected = []

    for item in data["items"]:
        item_id = item["id"]
        weight = item["weight"]
        fragile = bool(item.get("fragile", False))

        if weight > limit:
            rejected.append(item_id)
            continue

        if fragile:
            boxes.append([item_id])
            continue

        for box in boxes:
            # Хрупкие коробки содержат ровно один товар и закрыты для других.
            if len(box) == 1 and _is_fragile_id(data["items"], box[0]):
                continue
            if sum(_weights_map(data["items"])[i] for i in box) + weight <= limit:
                box.append(item_id)
                break
        else:
            boxes.append([item_id])

    return {"boxes": boxes, "rejected": rejected}
>>>
<<<FILE src/app.py
def solve(data: dict) -> dict:
    limit = data["limit"]
    items = data["items"]

    boxes = []
    rejected = []
    box_loads = []      # текущий вес каждой коробки
    box_locked = []     # True, если коробка закрыта (хрупкий товар внутри)

    for item in items:
        item_id = item["id"]
        weight = item["weight"]
        fragile = bool(item.get("fragile", False))

        # REQ-0004: слишком тяжёлый — в rejected, даже если хрупкий.
        if weight > limit:
            rejected.append(item_id)
            continue

        # REQ-0003: хрупкий едет один в новой коробке.
        if fragile:
            boxes.append([item_id])
            box_loads.append(weight)
            box_locked.append(True)
            continue

        # REQ-0002: первый подходящий по порядку ящик.
        placed = False
        for i, box in enumerate(boxes):
            if box_locked[i]:
                continue
            if box_loads[i] + weight <= limit:  # REQ-0001: ровно limit допустимо
                box.append(item_id)
                box_loads[i] += weight
                placed = True
                break

        if not placed:
            boxes.append([item_id])
            box_loads.append(weight)
            box_locked.append(False)

    # REQ-0005: каждый товар либо в коробке, либо в rejected — обеспечено логикой выше.
    return {"boxes": boxes, "rejected": rejected}
>>>

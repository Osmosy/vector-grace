<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 382, "completion_tokens": 539, "total_tokens": 921, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0003268, "allowance": 0.0003268, "tokens": {"input": 382, "output": 539, "reasoning": 0, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
def solve(data: dict) -> dict:
    limit = data["limit"]
    boxes = []
    rejected = []

    for item in data["items"]:
        item_id = item["id"]
        weight = item["weight"]
        fragile = item.get("fragile", False)

        if weight > limit:
            rejected.append(item_id)
            continue

        if fragile:
            boxes.append([item_id])
            continue

        placed = False
        for box in boxes:
            if len(box) == 1 and len(boxes) and _is_fragile_box(data, box):
                continue
            box_weight = sum(_weight_of(data, i) for i in box)
            if box_weight + weight <= limit:
                box.append(item_id)
                placed = True
                break
        if not placed:
            boxes.append([item_id])

    return {"boxes": boxes, "rejected": rejected}
>>>
Вижу ошибку в своём черновике — `_is_fragile_box` и `_weight_of` не определены, и логика определения хрупкой коробки неверна. Вот исправленная, корректная версия:

<<<FILE src/app.py
def solve(data: dict) -> dict:
    limit = data["limit"]
    boxes = []          # список [id товаров, суммарный вес, хрупкая?]
    rejected = []

    for item in data["items"]:
        item_id = item["id"]
        weight = item["weight"]
        fragile = bool(item.get("fragile", False))

        # REQ-0004: слишком тяжёлый — отклоняем, даже если хрупкий
        if weight > limit:
            rejected.append(item_id)
            continue

        # REQ-0003: хрупкий едет один в новой коробке
        if fragile:
            boxes.append({"ids": [item_id], "weight": weight, "fragile": True})
            continue

        # REQ-0002: обычный — в первую подходящую коробку
        placed = False
        for box in boxes:
            if box["fragile"]:
                continue
            if box["weight"] + weight <= limit:
                box["ids"].append(item_id)
                box["weight"] += weight
                placed = True
                break
        if not placed:
            boxes.append({"ids": [item_id], "weight": weight, "fragile": False})

    return {
        "boxes": [box["ids"] for box in boxes],
        "rejected": rejected,
    }
>>>

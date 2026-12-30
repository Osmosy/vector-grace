<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 382, "completion_tokens": 1192, "total_tokens": 1574, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 2}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0006533, "allowance": 0.0006533, "tokens": {"input": 382, "output": 1192, "reasoning": 2, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
"""Раскладка товаров по коробкам."""


def solve(data: dict) -> dict:
    """Разложить товары по коробкам согласно REQ-0001..REQ-0005."""
    limit = data["limit"]
    boxes = []
    rejected = []

    for item in data.get("items", []):
        item_id = item["id"]
        weight = item["weight"]
        fragile = item.get("fragile", False)

        # REQ-0004: слишком тяжёлый — в rejected, даже если хрупкий.
        if weight > limit:
            rejected.append(item_id)
            continue

        if fragile:
            # REQ-0003: хрупкий — один в новой коробке.
            boxes.append([item_id])
            continue

        # REQ-0002: первая коробка, куда помещается.
        placed = False
        for box in boxes:
            if sum(data_items_weights) + weight <= limit:
                pass
            else:
                continue
        # (пересчитаем веса корректно ниже)

        placed = False
        for box in boxes:
            if _box_weight(box, data["items"]) + weight <= limit:
                box.append(item_id)
                placed = True
                break
        if not placed:
            boxes.append([item_id])

    return {"boxes": boxes, "rejected": rejected}


def _box_weight(box, items):
    """Суммарный вес товаров в коробке (список id)."""
    weights = {it["id"]: it["weight"] for it in items}
    return sum(weights[i] for i in box)
>>>

Погодите — приведённый выше черновик содержит лишний фрагмент. Сдаю чистовую версию:

<<<FILE src/app.py
"""Раскладка товаров по коробкам."""


def solve(data: dict) -> dict:
    """Разложить товары по коробкам согласно REQ-0001..REQ-0005.

    - REQ-0001: вес коробки <= limit (ровно limit допустимо).
    - REQ-0002: обычный товар — в первую подходящую коробку, иначе новая.
    - REQ-0003: хрупкий товар — один, в новой коробке.
    - REQ-0004: товар тяжелее limit — в rejected, даже хрупкий.
    - REQ-0005: каждый товар ровно в одной коробке или в rejected.
    """
    limit = data["limit"]
    items = data.get("items", [])
    weights = {item["id"]: item["weight"] for item in items}

    boxes = []          # списки id в порядке укладки
    box_weights = []    # текущий вес каждой коробки
    rejected = []       # id отклонённых, в порядке товаров

    for item in items:
        item_id = item["id"]
        weight = item["weight"]
        fragile = item.get("fragile", False)

        # REQ-0004
        if weight > limit:
            rejected.append(item_id)
            continue

        if fragile:
            # REQ-0003: новая коробка только для него.
            boxes.append([item_id])
            box_weights.append(weight)
            continue

        # REQ-0002
        placed = False
        for i, box in enumerate(boxes):
            if box_weights[i] + weight <= limit:
                box.append(item_id)
                box_weights[i] += weight
                placed = True
                break
        if not placed:
            boxes.append([item_id])
            box_weights.append(weight)

    return {"boxes": boxes, "rejected": rejected}
>>>

Извиняюсь за шум — финальный ответ, один чистый файл:

<<<FILE src/app.py
"""Раскладка товаров по коробкам."""


def solve(data: dict) -> dict:
    """Разложить товары по коробкам согласно REQ-0001..REQ-0005.

    - REQ-0001: вес коробки <= limit (ровно limit допустимо).
    - REQ-0002: обычный товар — в первую подходящую коробку, иначе новая.
    - REQ-0003: хрупкий товар — один, в новой коробке.
    - REQ-0004: товар тяжелее limit — в rejected, даже хрупкий.
    - REQ-0005: каждый товар ровно в одной коробке или в rejected.
    """
    limit = data["limit"]
    items = data.get("items", [])

    boxes = []          # списки id в порядке укладки
    box_weights = []    # текущий вес каждой коробки
    rejected = []       # id отклонённых, в порядке товаров

    for item in items:
        item_id = item["id"]
        weight = item["weight"]
        fragile = item.get("fragile", False)

        # REQ-0004: слишком тяжёлый — отклоняем, даже если хрупкий.
        if weight > limit:
            rejected.append(item_id)
            continue

        if fragile:
            # REQ-0003: хрупкий — один в новой коробке.
            boxes.append([item_id])
            box_weights.append(weight)
            continue

        # REQ-0002: первая коробка, куда помещается.
        placed = False
        for i, box in enumerate(boxes):
            if box_weights[i] + weight <= limit:
                box.append(item_id)
                box_weights[i] += weight
                placed = True
                break
        if not placed:
            boxes.append([item_id])
            box_weights.append(weight)

    return {"boxes": boxes, "rejected": rejected}
>>>

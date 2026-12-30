<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 459, "completion_tokens": 478, "total_tokens": 937, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 2}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00030785, "allowance": 0.00030785, "tokens": {"input": 459, "output": 478, "reasoning": 2, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
def solve(data: dict) -> dict:
    limit = data["limit"]
    boxes = []
    rejected = []

    for item in data["items"]:
        weight = item["weight"]
        fragile = item.get("fragile", False)

        if weight > limit:
            rejected.append(item["id"])
            continue

        if fragile:
            boxes.append([item["id"]])
            continue

        placed = False
        for box in boxes:
            if sum_of_box(box, data["items"]) + weight <= limit:
                box.append(item["id"])
                placed = True
                break
        if not placed:
            boxes.append([item["id"]])

    return {"boxes": boxes, "rejected": rejected}


def sum_of_box(box, items):
    weights = {i["id"]: i["weight"] for i in items}
    return sum(weights[i] for i in box)
>>>

Хм, но это нарушает REQ-0003: в коробку с хрупким товаром больше ничего не кладут — а у меня обычный товар мог бы попасть в неё, если вес позволяет. Исправляю: хрупкая коробка закрыта навсегда. Также уберу неэффективный пересчёт суммы.

<<<FILE src/app.py
def solve(data: dict) -> dict:
    limit = data["limit"]
    boxes = []          # список [текущий_вес, [id...], закрыта_ли]
    rejected = []

    for item in data["items"]:
        item_id = item["id"]
        weight = item["weight"]
        fragile = item.get("fragile", False)

        if weight > limit:
            rejected.append(item_id)
            continue

        if fragile:
            boxes.append([weight, [item_id], True])
            continue

        placed = False
        for box in boxes:
            if not box[2] and box[0] + weight <= limit:
                box[0] += weight
                box[1].append(item_id)
                placed = True
                break
        if not placed:
            boxes.append([weight, [item_id], False])

    return {"boxes": [box[1] for box in boxes], "rejected": rejected}
>>>

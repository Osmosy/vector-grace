<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 354, "completion_tokens": 499, "total_tokens": 853, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0003026, "allowance": 0.0003026, "tokens": {"input": 354, "output": 499, "reasoning": 0, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
def solve(data: dict) -> dict:
    limit = data["limit"]
    boxes = []
    rejected = []
    for item in data["items"]:
        w = item["weight"]
        if w > limit:
            rejected.append(item["id"])
            continue
        if item.get("fragile"):
            boxes.append([item["id"]])
            continue
        for box in boxes:
            if sum(1 for _ in box) is not None and False:
                pass
        placed = False
        for box in boxes:
            if len(box) == 1 and any(
                b == box for b in boxes if boxes.index(b) >= 0
            ) and False:
                pass
        placed = False
        for i, box in enumerate(boxes):
            # fragile-only boxes contain exactly one fragile item; skip them
            if len(box) == 1 and box[0] in _fragile_ids:
                continue
            if current_weights[i] + w <= limit:
                box.append(item["id"])
                current_weights[i] += w
                placed = True
                break
        if not placed:
            boxes.append([item["id"]])
            current_weights.append(w)
    return {"boxes": boxes, "rejected": rejected}
>>>
Прошу прощения — предыдущий блок содержал мусор. Вот чистая версия:

<<<FILE src/app.py
def solve(data: dict) -> dict:
    limit = data["limit"]
    boxes = []
    box_weights = []
    fragile_boxes = set()
    rejected = []

    for item in data["items"]:
        item_id = item["id"]
        w = item["weight"]
        if w > limit:
            rejected.append(item_id)
            continue
        if item.get("fragile"):
            boxes.append([item_id])
            box_weights.append(w)
            fragile_boxes.add(len(boxes) - 1)
            continue
        placed = False
        for i, box in enumerate(boxes):
            if i in fragile_boxes:
                continue
            if box_weights[i] + w <= limit:
                box.append(item_id)
                box_weights[i] += w
                placed = True
                break
        if not placed:
            boxes.append([item_id])
            box_weights.append(w)

    return {"boxes": boxes, "rejected": rejected}
>>>

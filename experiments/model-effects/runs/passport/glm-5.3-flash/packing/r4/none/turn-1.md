<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 354, "completion_tokens": 772, "total_tokens": 1126, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0004391, "allowance": 0.0004391, "tokens": {"input": 354, "output": 772, "reasoning": 0, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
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
            if len(box) == 1:
                # could be fragile-only box; need weight check anyway
                pass
            # compute box weight
            total = 0
            for i in data["items"]:
                if i["id"] in box:
                    total += i["weight"]
            if total + w <= limit:
                box.append(item["id"])
                break
        else:
            boxes.append([item["id"]])
    return {"boxes": boxes, "rejected": rejected}
>>>

Подождите — в предыдущем блоке есть ошибка: хрупкий товар, который уже уложен один, всё ещё может быть «первой коробкой» в цикле. Исправленный файл:

<<<FILE src/app.py
def solve(data: dict) -> dict:
    limit = data["limit"]
    boxes = []
    rejected = []
    weights = {}
    for item in data["items"]:
        weights[item["id"]] = item["weight"]

    for item in data["items"]:
        w = item["weight"]
        if w > limit:
            rejected.append(item["id"])
            continue
        if item.get("fragile"):
            boxes.append([item["id"]])
            continue
        placed = False
        for box in boxes:
            if len(box) == 1 and weights[box[0]] != w or True:
                pass
            total = sum(weights[i] for i in box)
            if total + w <= limit and not _is_fragile_box(box, data):
                box.append(item["id"])
                placed = True
                break
        if not placed:
            boxes.append([item["id"]])
    return {"boxes": boxes, "rejected": rejected}


def _is_fragile_box(box, data):
    frag = {i["id"]: i.get("fragile", False) for i in data["items"]}
    return len(box) == 1 and frag[box[0]]
>>>

Финальная версия (чистая, без промежуточных ошибок):

<<<FILE src/app.py
def solve(data: dict) -> dict:
    limit = data["limit"]
    boxes = []          # each: {"ids": [...], "weight": int, "fragile": bool}
    rejected = []

    for item in data["items"]:
        item_id = item["id"]
        w = item["weight"]
        fragile = item.get("fragile", False)

        if w > limit:                      # REQ-0004
            rejected.append(item_id)
            continue

        if fragile:                        # REQ-0003
            boxes.append({"ids": [item_id], "weight": w, "fragile": True})
            continue

        placed = False
        for box in boxes:                  # REQ-0002
            if box["fragile"]:
                continue
            if box["weight"] + w <= limit:
                box["ids"].append(item_id)
                box["weight"] += w
                placed = True
                break
        if not placed:
            boxes.append({"ids": [item_id], "weight": w, "fragile": False})

    return {
        "boxes": [box["ids"] for box in boxes],
        "rejected": rejected,
    }
>>>

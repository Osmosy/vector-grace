# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи packing</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes></log-codes>
# </module-contract>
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

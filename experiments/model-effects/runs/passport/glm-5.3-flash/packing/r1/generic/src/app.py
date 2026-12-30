# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи packing</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes></log-codes>
# </module-contract>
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

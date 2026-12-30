# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи packing</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes></log-codes>
# </module-contract>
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

# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи packing</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes></log-codes>
# </module-contract>
from typing import Any, Dict, List


def solve(data: dict) -> dict:
    limit = data.get("limit")
    items = data.get("items", [])

    boxes: List[List[Any]] = []
    box_weights: List[float] = []
    sealed: List[bool] = []
    rejected: List[Any] = []

    for item in items:
        item_id = item.get("id")
        weight = item.get("weight")
        fragile = bool(item.get("fragile", False))

        if weight > limit:
            rejected.append(item_id)
            continue

        if fragile:
            boxes.append([item_id])
            box_weights.append(weight)
            sealed.append(True)
            continue

        placed = False
        for index, box_weight in enumerate(box_weights):
            if sealed[index]:
                continue
            if box_weight + weight <= limit:
                boxes[index].append(item_id)
                box_weights[index] += weight
                placed = True
                break

        if not placed:
            boxes.append([item_id])
            box_weights.append(weight)
            sealed.append(False)

    return {"boxes": boxes, "rejected": rejected}

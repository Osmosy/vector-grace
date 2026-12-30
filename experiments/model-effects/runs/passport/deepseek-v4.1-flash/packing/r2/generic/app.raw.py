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

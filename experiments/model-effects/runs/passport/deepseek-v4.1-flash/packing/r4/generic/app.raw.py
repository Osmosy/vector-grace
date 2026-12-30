from typing import Any


def solve(data: dict[str, Any]) -> dict[str, list]:
    limit = data["limit"]
    items = data.get("items", [])

    boxes: list[list[str]] = []
    box_weights: list[Any] = []
    sealed: list[bool] = []
    rejected: list[str] = []

    for item in items:
        item_id = item["id"]
        weight = item["weight"]

        if weight > limit:
            rejected.append(item_id)
            continue

        if item.get("fragile", False):
            boxes.append([item_id])
            box_weights.append(weight)
            sealed.append(True)
            continue

        for index, current_weight in enumerate(box_weights):
            if not sealed[index] and current_weight + weight <= limit:
                boxes[index].append(item_id)
                box_weights[index] = current_weight + weight
                break
        else:
            boxes.append([item_id])
            box_weights.append(weight)
            sealed.append(False)

    return {"boxes": boxes, "rejected": rejected}

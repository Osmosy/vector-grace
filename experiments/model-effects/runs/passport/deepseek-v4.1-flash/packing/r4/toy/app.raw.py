def solve(data: dict) -> dict:
    limit = data["limit"]
    boxes = []
    box_weights = []
    sealed = []
    rejected = []

    for item in data["items"]:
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

        placed = False
        for i, box in enumerate(boxes):
            if not sealed[i] and box_weights[i] + weight <= limit:
                box.append(item_id)
                box_weights[i] += weight
                placed = True
                break

        if not placed:
            boxes.append([item_id])
            box_weights.append(weight)
            sealed.append(False)

    return {"boxes": boxes, "rejected": rejected}

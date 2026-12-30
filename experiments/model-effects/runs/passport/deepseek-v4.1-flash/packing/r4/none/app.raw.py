def solve(data: dict) -> dict:
    limit = data["limit"]
    boxes = []
    weights = []
    sealed = []
    rejected = []

    for item in data.get("items", []):
        item_id = item["id"]
        weight = item["weight"]
        fragile = item.get("fragile", False)

        if weight > limit:
            rejected.append(item_id)
            continue

        if fragile:
            boxes.append([item_id])
            weights.append(weight)
            sealed.append(True)
            continue

        placed = False
        for i, box in enumerate(boxes):
            if not sealed[i] and weights[i] + weight <= limit:
                box.append(item_id)
                weights[i] += weight
                placed = True
                break

        if not placed:
            boxes.append([item_id])
            weights.append(weight)
            sealed.append(False)

    return {"boxes": boxes, "rejected": rejected}

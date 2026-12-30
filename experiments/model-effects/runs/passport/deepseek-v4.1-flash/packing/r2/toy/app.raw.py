def solve(data: dict) -> dict:
    limit = data["limit"]
    items = data["items"]

    boxes = []
    box_weights = []
    sealed = []
    rejected = []

    for item in items:
        item_id = item["id"]
        weight = item["weight"]
        fragile = item["fragile"]

        if weight > limit:
            rejected.append(item_id)
            continue

        if fragile:
            boxes.append([item_id])
            box_weights.append(weight)
            sealed.append(True)
            continue

        placed = False
        for index in range(len(boxes)):
            if not sealed[index] and box_weights[index] + weight <= limit:
                boxes[index].append(item_id)
                box_weights[index] += weight
                placed = True
                break

        if not placed:
            boxes.append([item_id])
            box_weights.append(weight)
            sealed.append(False)

    return {"boxes": boxes, "rejected": rejected}

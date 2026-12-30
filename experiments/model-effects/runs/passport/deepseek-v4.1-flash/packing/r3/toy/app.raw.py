def solve(data: dict) -> dict:
    limit = data["limit"]
    items = data["items"]

    boxes = []
    weights = []
    sealed = []
    rejected = []

    for item in items:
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

        for index in range(len(boxes)):
            if not sealed[index] and weights[index] + weight <= limit:
                boxes[index].append(item_id)
                weights[index] += weight
                break
        else:
            boxes.append([item_id])
            weights.append(weight)
            sealed.append(False)

    return {"boxes": boxes, "rejected": rejected}

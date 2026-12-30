def solve(data: dict) -> dict:
    limit = data["limit"]
    items = data.get("items", [])

    boxes = []
    box_weights = []
    sealed_boxes = []
    rejected = []

    for item in items:
        item_id = item["id"]
        weight = item["weight"]

        if weight > limit:
            rejected.append(item_id)
            continue

        if item.get("fragile", False):
            boxes.append([item_id])
            box_weights.append(weight)
            sealed_boxes.append(True)
            continue

        placed = False
        for index, box in enumerate(boxes):
            if sealed_boxes[index]:
                continue
            if box_weights[index] + weight <= limit:
                box.append(item_id)
                box_weights[index] += weight
                placed = True
                break

        if not placed:
            boxes.append([item_id])
            box_weights.append(weight)
            sealed_boxes.append(False)

    return {"boxes": boxes, "rejected": rejected}

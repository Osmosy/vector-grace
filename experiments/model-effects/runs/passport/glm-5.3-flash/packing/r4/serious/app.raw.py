def solve(data: dict) -> dict:
    limit = data["limit"]
    boxes = []
    box_loads = []
    rejected = []

    for item in data["items"]:
        item_id = item["id"]
        weight = item["weight"]
        fragile = item.get("fragile", False)

        if weight > limit:
            rejected.append(item_id)
            continue

        if fragile:
            boxes.append([item_id])
            box_loads.append(weight)
            continue

        placed = False
        for i, load in enumerate(box_loads):
            if load + weight <= limit:
                boxes[i].append(item_id)
                box_loads[i] += weight
                placed = True
                break

        if not placed:
            boxes.append([item_id])
            box_loads.append(weight)

    return {"boxes": boxes, "rejected": rejected}

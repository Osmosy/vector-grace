from decimal import Decimal


def solve(data: dict) -> dict:
    limit = Decimal(str(data["limit"]))
    items = data.get("items") or []

    boxes = []
    loads = []
    sealed = []
    rejected = []

    for item in items:
        item_id = item["id"]
        weight = Decimal(str(item["weight"]))
        fragile = bool(item.get("fragile", False))

        if weight > limit:
            rejected.append(item_id)
            continue

        if fragile:
            boxes.append([item_id])
            loads.append(weight)
            sealed.append(True)
            continue

        placed = False
        for index in range(len(boxes)):
            if not sealed[index] and loads[index] + weight <= limit:
                boxes[index].append(item_id)
                loads[index] += weight
                placed = True
                break

        if not placed:
            boxes.append([item_id])
            loads.append(weight)
            sealed.append(False)

    return {"boxes": boxes, "rejected": rejected}

def solve(data: dict) -> dict:
    limit = data["limit"]
    boxes = []
    weights = []
    fragile = []
    rejected = []

    for item in data["items"]:
        w = item["weight"]
        if w > limit:
            rejected.append(item["id"])
            continue
        if item.get("fragile"):
            boxes.append([item["id"]])
            weights.append(w)
            fragile.append(True)
            continue
        placed = False
        for i, box in enumerate(boxes):
            if not fragile[i] and weights[i] + w <= limit:
                box.append(item["id"])
                weights[i] += w
                placed = True
                break
        if not placed:
            boxes.append([item["id"]])
            weights.append(w)
            fragile.append(False)

    return {"boxes": boxes, "rejected": rejected}

def solve(data: dict) -> dict:
    limit = data["limit"]
    boxes = []
    weights = []
    fragile = set()
    rejected = []
    for item in data["items"]:
        wid = item["id"]
        w = item["weight"]
        if w > limit:
            rejected.append(wid)
            continue
        if item.get("fragile"):
            boxes.append([wid])
            weights.append(w)
            fragile.add(wid)
            continue
        placed = False
        for i, box in enumerate(boxes):
            if wid in fragile:
                continue
            if weights[i] + w <= limit:
                box.append(wid)
                weights[i] += w
                placed = True
                break
        if not placed:
            boxes.append([wid])
            weights.append(w)
    return {"boxes": boxes, "rejected": rejected}

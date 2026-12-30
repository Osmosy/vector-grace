def solve(data: dict) -> dict:
    limit = data["limit"]
    boxes = []
    rejected = []
    weights = {it["id"]: it["weight"] for it in data["items"]}
    fragile_ids = {it["id"] for it in data["items"] if it.get("fragile")}
    for item in data["items"]:
        w = item["weight"]
        iid = item["id"]
        if w > limit:
            rejected.append(iid)
            continue
        if iid in fragile_ids:
            boxes.append([iid])
            continue
        placed = False
        for box in boxes:
            if len(box) == 1 and box[0] in fragile_ids:
                continue
            if sum(weights[b] for b in box) + w <= limit:
                box.append(iid)
                placed = True
                break
        if not placed:
            boxes.append([iid])
    return {"boxes": boxes, "rejected": rejected}

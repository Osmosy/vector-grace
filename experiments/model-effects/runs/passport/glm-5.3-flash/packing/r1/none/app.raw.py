def solve(data: dict) -> dict:
    limit = data["limit"]
    boxes = []
    weights = []
    rejected = []
    fragile_ids = {it["id"] for it in data["items"] if it.get("fragile")}

    for item in data["items"]:
        wid = item["weight"]
        iid = item["id"]

        if wid > limit:
            rejected.append(iid)
            continue

        if iid in fragile_ids:
            boxes.append([iid])
            weights.append(wid)
            continue

        placed = False
        for idx, box in enumerate(boxes):
            if any(x in fragile_ids for x in box):
                continue
            if weights[idx] + wid <= limit:
                box.append(iid)
                weights[idx] += wid
                placed = True
                break

        if not placed:
            boxes.append([iid])
            weights.append(wid)

    return {"boxes": boxes, "rejected": rejected}

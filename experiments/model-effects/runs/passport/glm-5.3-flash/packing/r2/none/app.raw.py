def solve(data: dict) -> dict:
    limit = data["limit"]
    boxes = []  # each box: [current_weight, [ids]]
    rejected = []

    for item in data["items"]:
        weight = item["weight"]
        if weight > limit:
            rejected.append(item["id"])
            continue
        if item.get("fragile"):
            boxes.append([weight, [item["id"]]])
            continue
        placed = False
        for box in boxes:
            if box[0] + weight <= limit:
                box[0] += weight
                box[1].append(item["id"])
                placed = True
                break
        if not placed:
            boxes.append([weight, [item["id"]]])

    return {"boxes": [b[1] for b in boxes], "rejected": rejected}

def solve(data: dict) -> dict:
    limit = data["limit"]
    boxes = []          # list of [total_weight, [ids]]
    rejected = []
    for item in data["items"]:
        wid, w = item["id"], item["weight"]
        if w > limit:
            rejected.append(wid)
            continue
        if item.get("fragile"):
            boxes.append([w, [wid]])
            continue
        for b in boxes:
            if b[0] + w <= limit:
                b[0] += w
                b[1].append(wid)
                break
        else:
            boxes.append([w, [wid]])
    return {"boxes": [b[1] for b in boxes], "rejected": rejected}

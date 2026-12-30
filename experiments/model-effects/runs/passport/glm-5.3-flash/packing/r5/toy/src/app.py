# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи packing</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes></log-codes>
# </module-contract>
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

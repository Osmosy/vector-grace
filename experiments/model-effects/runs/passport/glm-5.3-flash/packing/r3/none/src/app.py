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
    box_weights = []
    fragile_boxes = set()
    rejected = []

    for item in data["items"]:
        item_id = item["id"]
        w = item["weight"]
        if w > limit:
            rejected.append(item_id)
            continue
        if item.get("fragile"):
            boxes.append([item_id])
            box_weights.append(w)
            fragile_boxes.add(len(boxes) - 1)
            continue
        placed = False
        for i, box in enumerate(boxes):
            if i in fragile_boxes:
                continue
            if box_weights[i] + w <= limit:
                box.append(item_id)
                box_weights[i] += w
                placed = True
                break
        if not placed:
            boxes.append([item_id])
            box_weights.append(w)

    return {"boxes": boxes, "rejected": rejected}

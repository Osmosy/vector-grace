# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи packing</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes></log-codes>
# </module-contract>
def solve(data: dict) -> dict:
    limit = data["limit"]
    boxes = []          # list of [remaining_capacity, is_fragile_locked]
    box_ids = []        # ids per box
    rejected = []

    for item in data["items"]:
        iid = item["id"]
        weight = item["weight"]
        fragile = item.get("fragile", False)

        if weight > limit:
            rejected.append(iid)
            continue

        if fragile:
            boxes.append([limit - weight, True])
            box_ids.append([iid])
            continue

        placed = False
        for i, box in enumerate(boxes):
            if not box[1] and box[0] >= weight:
                box[0] -= weight
                box_ids[i].append(iid)
                placed = True
                break
        if not placed:
            boxes.append([limit - weight, False])
            box_ids.append([iid])

    return {"boxes": box_ids, "rejected": rejected}

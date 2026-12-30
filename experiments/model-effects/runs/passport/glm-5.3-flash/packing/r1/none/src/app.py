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

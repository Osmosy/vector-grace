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
    rejected = []

    for item in data["items"]:
        weight = item["weight"]
        if weight > limit:
            rejected.append(item["id"])
            continue

        if item.get("fragile"):
            boxes.append([item["id"]])
            continue

        placed = False
        for box in boxes:
            if sum(data_by_id(item_id, data["items"]) for item_id in box) + weight <= limit:
                box.append(item["id"])
                placed = True
                break
        if not placed:
            boxes.append([item["id"]])

    return {"boxes": boxes, "rejected": rejected}


def data_by_id(item_id, items):
    for it in items:
        if it["id"] == item_id:
            return it["weight"]
    return 0

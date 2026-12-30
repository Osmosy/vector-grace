# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи packing</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes></log-codes>
# </module-contract>
def solve(data: dict) -> dict:
    limit = data["limit"]
    boxes = []          # список [текущий_вес, [id...], закрыта_ли]
    rejected = []

    for item in data["items"]:
        item_id = item["id"]
        weight = item["weight"]
        fragile = item.get("fragile", False)

        if weight > limit:
            rejected.append(item_id)
            continue

        if fragile:
            boxes.append([weight, [item_id], True])
            continue

        placed = False
        for box in boxes:
            if not box[2] and box[0] + weight <= limit:
                box[0] += weight
                box[1].append(item_id)
                placed = True
                break
        if not placed:
            boxes.append([weight, [item_id], False])

    return {"boxes": [box[1] for box in boxes], "rejected": rejected}

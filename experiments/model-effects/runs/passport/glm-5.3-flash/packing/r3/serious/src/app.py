# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи packing</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes></log-codes>
# </module-contract>
def solve(data: dict) -> dict:
    limit = data["limit"]
    boxes = []          # список коробок: каждая — список id
    box_weights = []    # текущий вес каждой коробки
    box_sealed = []     # True, если коробка закрыта (хрупкий товар)
    rejected = []

    for item in data["items"]:
        item_id = item["id"]
        weight = item["weight"]
        fragile = item.get("fragile", False)

        if weight > limit:                      # REQ-0004
            rejected.append(item_id)
            continue

        if fragile:                             # REQ-0003
            boxes.append([item_id])
            box_weights.append(weight)
            box_sealed.append(True)
            continue

        placed = False
        for i, box in enumerate(boxes):         # REQ-0002
            if box_sealed[i]:
                continue
            if box_weights[i] + weight <= limit:  # REQ-0001
                box.append(item_id)
                box_weights[i] += weight
                placed = True
                break
        if not placed:
            boxes.append([item_id])
            box_weights.append(weight)
            box_sealed.append(False)

    return {"boxes": boxes, "rejected": rejected}  # REQ-0005

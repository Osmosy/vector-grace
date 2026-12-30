# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи packing</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes></log-codes>
# </module-contract>
def solve(data: dict) -> dict:
    limit = data["limit"]
    items = data["items"]

    boxes = []
    box_weights = []
    boxes_accept_items = []

    rejected = []

    for item in items:
        item_id = item["id"]
        weight = item["weight"]
        fragile = item.get("fragile", False)

        if weight > limit:
            rejected.append(item_id)
            continue

        if fragile:
            boxes.append([item_id])
            box_weights.append(weight)
            boxes_accept_items.append(False)
            continue

        placed = False

        for index in range(len(boxes)):
            if (
                boxes_accept_items[index]
                and box_weights[index] + weight <= limit
            ):
                boxes[index].append(item_id)
                box_weights[index] += weight
                placed = True
                break

        if not placed:
            boxes.append([item_id])
            box_weights.append(weight)
            boxes_accept_items.append(True)

    return {
        "boxes": boxes,
        "rejected": rejected,
    }

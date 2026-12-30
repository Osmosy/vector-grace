# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи packing</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes></log-codes>
# </module-contract>
def solve(data: dict) -> dict:
    limit = data["limit"]
    items = data.get("items", [])

    boxes = []
    box_weights = []
    closed_boxes = set()
    rejected = []

    for item in items:
        item_id = item["id"]
        weight = item["weight"]
        fragile = item.get("fragile", False)

        if weight > limit:
            rejected.append(item_id)
            continue

        if fragile:
            box_index = len(boxes)
            boxes.append([item_id])
            box_weights.append(weight)
            closed_boxes.add(box_index)
            continue

        target_box = None
        for box_index, current_weight in enumerate(box_weights):
            if box_index in closed_boxes:
                continue
            if current_weight + weight <= limit:
                target_box = box_index
                break

        if target_box is None:
            boxes.append([item_id])
            box_weights.append(weight)
        else:
            boxes[target_box].append(item_id)
            box_weights[target_box] += weight

    return {"boxes": boxes, "rejected": rejected}

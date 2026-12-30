# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи packing</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes></log-codes>
# </module-contract>
from decimal import Decimal


def _to_decimal(value) -> Decimal:
    return Decimal(str(value))


def solve(data: dict) -> dict:
    limit = _to_decimal(data["limit"])
    items = data["items"]

    boxes = []
    box_weights = []
    closed_boxes = []
    rejected = []

    for item in items:
        item_id = item["id"]
        weight = _to_decimal(item["weight"])
        fragile = bool(item.get("fragile", False))

        if weight > limit:
            rejected.append(item_id)
            continue

        if fragile:
            boxes.append([item_id])
            box_weights.append(weight)
            closed_boxes.append(True)
            continue

        placed = False
        for index in range(len(boxes)):
            if closed_boxes[index]:
                continue
            if box_weights[index] + weight <= limit:
                boxes[index].append(item_id)
                box_weights[index] += weight
                placed = True
                break

        if not placed:
            boxes.append([item_id])
            box_weights.append(weight)
            closed_boxes.append(False)

    return {
        "boxes": boxes,
        "rejected": rejected,
    }

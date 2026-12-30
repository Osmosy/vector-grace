# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи packing</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes></log-codes>
# </module-contract>
from fractions import Fraction
from typing import Any


def _to_weight(value: Any) -> Fraction:
    """Convert a numeric weight to an exact rational value."""
    if isinstance(value, Fraction):
        return value
    if isinstance(value, int):
        return Fraction(value)
    return Fraction(str(value))


def solve(data: dict) -> dict:
    limit = _to_weight(data["limit"])
    items = data.get("items") or []

    boxes: list[list[Any]] = []
    box_weights: list[Fraction] = []
    sealed: list[bool] = []
    rejected: list[Any] = []

    for item in items:
        item_id = item["id"]
        weight = _to_weight(item["weight"])

        if weight > limit:
            rejected.append(item_id)
            continue

        if item.get("fragile", False):
            boxes.append([item_id])
            box_weights.append(weight)
            sealed.append(True)
            continue

        for index in range(len(boxes)):
            if not sealed[index] and box_weights[index] + weight <= limit:
                boxes[index].append(item_id)
                box_weights[index] += weight
                break
        else:
            boxes.append([item_id])
            box_weights.append(weight)
            sealed.append(False)

    return {"boxes": boxes, "rejected": rejected}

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
    rejected = []

    for item in items:
        item_id = item["id"]
        weight = item["weight"]

        if weight > limit:
            rejected.append(item_id)
            continue

        if item.get("fragile", False):
            boxes.append({
                "items": [item_id],
                "weight": weight,
                "sealed": True,
            })
            continue

        for box in boxes:
            if not box["sealed"] and box["weight"] + weight <= limit:
                box["items"].append(item_id)
                box["weight"] += weight
                break
        else:
            boxes.append({
                "items": [item_id],
                "weight": weight,
                "sealed": False,
            })

    return {
        "boxes": [box["items"] for box in boxes],
        "rejected": rejected,
    }

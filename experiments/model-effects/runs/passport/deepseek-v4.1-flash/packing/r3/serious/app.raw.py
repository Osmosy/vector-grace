from decimal import Decimal


def solve(data: dict) -> dict:
    limit = Decimal(str(data["limit"]))
    boxes = []
    rejected = []

    for item in data["items"]:
        item_id = item["id"]
        weight = Decimal(str(item["weight"]))
        fragile = bool(item.get("fragile", False))

        if weight > limit:
            rejected.append(item_id)
            continue

        if fragile:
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

from decimal import Decimal


def solve(data: dict) -> dict:
    limit = Decimal(str(data["limit"]))
    boxes, rejected = [], []  # коробка: [id…], вес, закрыта
    for it in data["items"]:
        try:
            weight = Decimal(str(it["weight"]))
        except Exception:  # noqa: BLE001 — битая запись не должна ронять остальные
            weight = None
        if weight is None or weight > limit:
            rejected.append(it.get("id"))
            continue
        if it.get("fragile", False):
            boxes.append([[it["id"]], weight, True])
            continue
        for b in boxes:
            if not b[2] and b[1] + weight <= limit:
                b[0].append(it["id"])
                b[1] += weight
                break
        else:
            boxes.append([[it["id"]], weight, False])
    return {"boxes": [b[0] for b in boxes], "rejected": rejected}

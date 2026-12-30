from fractions import Fraction


def solve(data: dict) -> dict:
    limit = Fraction(str(data["limit"]))
    boxes = []
    loads = []
    locked = []
    rejected = []

    for item in data["items"]:
        item_id = item["id"]
        weight = Fraction(str(item["weight"]))

        if weight > limit:
            rejected.append(item_id)
            continue

        if item["fragile"]:
            boxes.append([item_id])
            loads.append(weight)
            locked.append(True)
            continue

        placed = False
        for index in range(len(boxes)):
            if (
                not locked[index]
                and loads[index] + weight <= limit
            ):
                boxes[index].append(item_id)
                loads[index] += weight
                placed = True
                break

        if not placed:
            boxes.append([item_id])
            loads.append(weight)
            locked.append(False)

    return {"boxes": boxes, "rejected": rejected}

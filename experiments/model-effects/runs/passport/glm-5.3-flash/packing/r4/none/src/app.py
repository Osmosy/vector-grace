# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи packing</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes></log-codes>
# </module-contract>
def solve(data: dict) -> dict:
    limit = data["limit"]
    boxes = []          # each: {"ids": [...], "weight": int, "fragile": bool}
    rejected = []

    for item in data["items"]:
        item_id = item["id"]
        w = item["weight"]
        fragile = item.get("fragile", False)

        if w > limit:                      # REQ-0004
            rejected.append(item_id)
            continue

        if fragile:                        # REQ-0003
            boxes.append({"ids": [item_id], "weight": w, "fragile": True})
            continue

        placed = False
        for box in boxes:                  # REQ-0002
            if box["fragile"]:
                continue
            if box["weight"] + w <= limit:
                box["ids"].append(item_id)
                box["weight"] += w
                placed = True
                break
        if not placed:
            boxes.append({"ids": [item_id], "weight": w, "fragile": False})

    return {
        "boxes": [box["ids"] for box in boxes],
        "rejected": rejected,
    }

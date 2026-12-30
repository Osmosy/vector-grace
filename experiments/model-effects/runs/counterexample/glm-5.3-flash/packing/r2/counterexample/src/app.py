# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи packing</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes>APP.SUMMARY BOX.OPENED BOX.SKIP ITEM.PLACED ITEM.REJECTED</log-codes>
# </module-contract>
def solve(data: dict) -> dict:
    from src.log import emit

    limit = data["limit"]
    boxes = []          # список {"fragile": bool, "load": int}
    box_ids = []        # списки id товаров
    rejected = []

    for item in data["items"]:
        iid = item["id"]
        w = item["weight"]
        fragile = item.get("fragile", False)

        if w > limit:
            emit("M-APP", "ITEM.REJECTED", "c-1", level="INFO",
                 req=["REQ-0004", "REQ-0005"],
                 detail={"item_id": iid, "weight": w, "limit": limit,
                         "reason": "too_heavy", "fragile": fragile})
            rejected.append(iid)
            continue

        if fragile:
            box_ids.append([iid])
            boxes.append({"fragile": True, "load": w})
            emit("M-APP", "BOX.OPENED", "c-1", level="INFO",
                 req=["REQ-0003"],
                 detail={"box_index": len(boxes) - 1, "limit": limit,
                         "for_item": iid, "fragile": True})
            emit("M-APP", "ITEM.PLACED", "c-1", level="INFO",
                 req=["REQ-0003", "REQ-0005"],
                 detail={"item_id": iid, "weight": w,
                         "box_index": len(boxes) - 1,
                         "box_load_after": w, "placement": "new",
                         "fragile": True, "box_shared_with_fragile": False})
            continue

        placed = False
        for i, box in enumerate(boxes):
            if box["fragile"]:
                emit("M-APP", "BOX.SKIP", "c-1", level="INFO",
                     req=["REQ-0003"],
                     detail={"box_index": i, "item_id": iid, "reason": "fragile"})
                continue
            if box["load"] + w > limit:
                emit("M-APP", "BOX.SKIP", "c-1", level="INFO",
                     req=["REQ-0001", "REQ-0002"],
                     detail={"box_index": i, "item_id": iid,
                             "reason": "overweight",
                             "box_load": box["load"], "item_weight": w})
                continue
            box["load"] += w
            box_ids[i].append(iid)
            placed = True
            emit("M-APP", "ITEM.PLACED", "c-1", level="INFO",
                 req=["REQ-0001", "REQ-0002", "REQ-0005"],
                 detail={"item_id": iid, "weight": w, "box_index": i,
                         "box_load_after": box["load"],
                         "placement": "existing", "fragile": False,
                         "box_shared_with_fragile": False})
            break

        if not placed:
            box_ids.append([iid])
            boxes.append({"fragile": False, "load": w})
            idx = len(boxes) - 1
            emit("M-APP", "BOX.OPENED", "c-1", level="INFO",
                 req=["REQ-0002"],
                 detail={"box_index": idx, "limit": limit,
                         "for_item": iid, "fragile": False})
            emit("M-APP", "ITEM.PLACED", "c-1", level="INFO",
                 req=["REQ-0001", "REQ-0002", "REQ-0005"],
                 detail={"item_id": iid, "weight": w, "box_index": idx,
                         "box_load_after": w, "placement": "new",
                         "fragile": False, "box_shared_with_fragile": False})

    total = len(data["items"])
    placed_count = total - len(rejected)
    emit("M-APP", "APP.SUMMARY", "c-1", level="INFO",
         req=["REQ-0005"],
         detail={"total": total, "placed": placed_count,
                 "rejected": len(rejected),
                 "accounted": placed_count + len(rejected),
                 "boxes": len(boxes)})

    return {"boxes": box_ids, "rejected": rejected}

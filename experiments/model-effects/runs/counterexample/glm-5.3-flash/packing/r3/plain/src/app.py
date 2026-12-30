# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи packing</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes>APP.BOX.CLOSED APP.BOX.OPEN APP.ITEM.PLACED APP.ITEM.REJECTED APP.SUMMARY</log-codes>
# </module-contract>
from src.log import emit


def solve(data: dict) -> dict:
    limit = data["limit"]
    boxes = []          # список списков id
    weights = []        # вес каждой коробки
    closed = set()      # индексы закрытых коробок
    rejected = []
    placed = []
    placed_ids = set()
    rejected_ids = set()

    for item in data["items"]:
        iid = item["id"]
        w = item["weight"]
        fragile = item.get("fragile", False)

        if w > limit:
            rejected.append(iid)
            rejected_ids.add(iid)
            emit("M-APP", "APP.ITEM.REJECTED", "c-7", level="INFO",
                 req=["REQ-0004"], detail={"id": iid, "weight": w,
                                           "reason": "over_limit", "fragile": fragile})
            continue

        if fragile:
            boxes.append([iid])
            weights.append(w)
            idx = len(boxes) - 1
            closed.add(idx)
            placed.append(iid)
            placed_ids.add(iid)
            emit("M-APP", "APP.BOX.OPEN", "c-5", level="INFO",
                 req=["REQ-0003"], detail={"reason": "fragile", "for_item": iid,
                                           "box_index": idx})
            emit("M-APP", "APP.ITEM.PLACED", "c-5", level="INFO",
                 req=["REQ-0003"], detail={"id": iid, "fragile": True,
                                           "box_index": idx, "box_total": w})
            emit("M-APP", "APP.BOX.CLOSED", "c-6", level="INFO",
                 req=["REQ-0003"], detail={"box_index": idx, "reason": "fragile",
                                           "for_item": iid})
            continue

        target = None
        for i, bw in enumerate(weights):
            if i not in closed and bw + w <= limit:
                target = i
                break

        if target is not None:
            boxes[target].append(iid)
            weights[target] += w
            placed.append(iid)
            placed_ids.add(iid)
            emit("M-APP", "APP.ITEM.PLACED", "c-3", level="INFO",
                 req=["REQ-0001", "REQ-0002"],
                 detail={"id": iid, "fragile": False, "box_index": target,
                         "box_total": weights[target]})
        else:
            boxes.append([iid])
            weights.append(w)
            idx = len(boxes) - 1
            placed.append(iid)
            placed_ids.add(iid)
            emit("M-APP", "APP.BOX.OPEN", "c-4", level="INFO",
                 req=["REQ-0002"], detail={"reason": "no_fit", "for_item": iid,
                                           "box_index": idx})
            emit("M-APP", "APP.ITEM.PLACED", "c-4", level="INFO",
                 req=["REQ-0001", "REQ-0002"],
                 detail={"id": iid, "fragile": False, "box_index": idx,
                         "box_total": w})

    all_ids = [it["id"] for it in data["items"]]
    duplicates = len(all_ids) - len(set(all_ids))
    intersection = len(placed_ids & rejected_ids)
    emit("M-APP", "APP.SUMMARY", "c-9", level="INFO",
         req=["REQ-0005"],
         detail={"placed": len(placed), "rejected": len(rejected),
                 "placed_plus_rejected": len(placed) + len(rejected),
                 "items_count": len(all_ids),
                 "duplicate_ids": duplicates,
                 "intersection_placed_rejected": intersection})

    return {"boxes": boxes, "rejected": rejected}

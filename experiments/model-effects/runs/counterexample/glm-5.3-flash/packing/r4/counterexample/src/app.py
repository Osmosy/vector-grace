# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи packing</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes>APP.BOX.OPENED APP.BOX.SKIPPED APP.FIT.CHECK APP.ITEM.PLACED APP.ITEM.REJECTED APP.SUMMARY</log-codes>
# </module-contract>
from src.log import emit


def solve(data: dict) -> dict:
    limit = data["limit"]
    boxes = []          # {"items": [...], "weight": int, "locked": bool}
    rejected = []
    placed_ids = set()
    rejected_ids = set()

    for item in data["items"]:
        iid = item["id"]
        w = item["weight"]
        fragile = item.get("fragile", False)
        duplicate = iid in placed_ids or iid in rejected_ids

        if w > limit:
            emit("M-APP", "APP.ITEM.REJECTED", "c-1", level="INFO",
                 req=["REQ-0004", "REQ-0005"],
                 detail={"item": iid, "weight": w, "limit": limit,
                         "overweight": True, "fragile": fragile,
                         "duplicate": duplicate})
            rejected.append(iid)
            rejected_ids.add(iid)
            continue

        if fragile:
            boxes.append({"items": [iid], "weight": w, "locked": True})
            placed_ids.add(iid)
            emit("M-APP", "APP.BOX.OPENED", "c-1", level="INFO",
                 req=["REQ-0003"],
                 detail={"box": len(boxes), "reason": "fragile",
                         "limit": limit, "item": iid, "item_weight": w})
            emit("M-APP", "APP.ITEM.PLACED", "c-1", level="INFO",
                 req=["REQ-0001", "REQ-0003", "REQ-0005"],
                 detail={"item": iid, "box": len(boxes), "weight": w,
                         "box_weight_after": w, "over_limit": False,
                         "fragile": True, "first_fit": True,
                         "into_locked": False, "duplicate": duplicate})
            continue

        target = None
        target_idx = None
        for idx, box in enumerate(boxes):
            if box["locked"]:
                emit("M-APP", "APP.BOX.SKIPPED", "c-1", level="INFO",
                     req=["REQ-0003"],
                     detail={"box": idx + 1, "item": iid, "reason": "locked"})
                continue
            if box["weight"] + w <= limit:
                target = box
                target_idx = idx
                emit("M-APP", "APP.FIT.CHECK", "c-1", level="INFO",
                     req=["REQ-0002"],
                     detail={"box": idx + 1, "item": iid, "fits": True,
                             "first_fit": True})
                break
            emit("M-APP", "APP.FIT.CHECK", "c-1", level="INFO",
                 req=["REQ-0002"],
                 detail={"box": idx + 1, "item": iid, "fits": False,
                         "first_fit": False})

        if target is not None:
            target["items"].append(iid)
            target["weight"] += w
            placed_ids.add(iid)
            emit("M-APP", "APP.ITEM.PLACED", "c-1", level="INFO",
                 req=["REQ-0001", "REQ-0002", "REQ-0005"],
                 detail={"item": iid, "box": target_idx + 1,
                         "weight": w, "box_weight_after": target["weight"],
                         "over_limit": target["weight"] > limit,
                         "fragile": False, "first_fit": True,
                         "into_locked": False, "duplicate": duplicate})
        else:
            boxes.append({"items": [iid], "weight": w, "locked": False})
            placed_ids.add(iid)
            emit("M-APP", "APP.BOX.OPENED", "c-1", level="INFO",
                 req=["REQ-0002"],
                 detail={"box": len(boxes), "reason": "no_fit",
                         "limit": limit, "item": iid, "item_weight": w})
            emit("M-APP", "APP.ITEM.PLACED", "c-1", level="INFO",
                 req=["REQ-0001", "REQ-0002", "REQ-0005"],
                 detail={"item": iid, "box": len(boxes), "weight": w,
                         "box_weight_after": w, "over_limit": False,
                         "fragile": False, "first_fit": True,
                         "into_locked": False, "duplicate": duplicate})

    for idx, box in enumerate(boxes):
        # fragile_alone: в коробке нет хрупкого, соседствующего с другими товарами
        fragile_alone = (not box["locked"]) or len(box["items"]) == 1
        emit("M-APP", "APP.SUMMARY", "c-1", level="INFO",
             req=["REQ-0003"],
             detail={"box": idx + 1, "items": box["items"],
                     "weight": box["weight"],
                     "fragile_alone": fragile_alone,
                     "locked": box["locked"]})

    accounted = len(placed_ids) + len(rejected_ids)
    all_accounted = accounted == len(data["items"])
    emit("M-APP", "APP.SUMMARY", "c-1", level="INFO",
         req=["REQ-0001", "REQ-0005"],
         detail={"boxes": [b["items"] for b in boxes],
                 "rejected": list(rejected),
                 "total": len(data["items"]),
                 "accounted": accounted,
                 "all_accounted": all_accounted})

    return {"boxes": [b["items"] for b in boxes], "rejected": list(rejected)}

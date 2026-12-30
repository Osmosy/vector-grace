# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи packing</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes>APP.LIMIT.EXACT APP.WEIGHTS.OK BOX.OPENED BOX.SEALED ITEM.PLACED ITEM.REJECTED RUN.SUMMARY</log-codes>
# </module-contract>
from src.log import emit


def solve(data: dict) -> dict:
    limit = data["limit"]
    boxes = []  # each: {"items": [...], "weight": int, "fragile": bool}
    rejected = []
    placed_ids = []
    rejected_ids = []
    rejected_set = set()

    def do_reject(iid, w, fragile):
        rejected.append(iid)
        rejected_ids.append(iid)
        rejected_set.add(iid)
        emit("M-APP", "ITEM.REJECTED", "c-7", level="INFO",
             req=["REQ-0004", "REQ-0005"],
             detail={"id": iid, "reason": "over_limit", "fragile": fragile,
                     "weight": w, "limit": limit,
                     "duplicate": False, "also_placed": False,
                     "was_rejected": False})

    def do_place(iid, w, fragile, rule, target, first_fit_index):
        b = boxes[target]
        b["items"].append(iid)
        b["weight"] += w
        placed_ids.append(iid)
        emit("M-APP", "ITEM.PLACED", "c-3", level="INFO",
             req=["REQ-0001", "REQ-0002", "REQ-0003", "REQ-0005"],
             detail={"id": iid, "rule": rule, "fragile": fragile,
                     "box_index": target,
                     "box_fragile": b["fragile"],
                     "box_weight_after": b["weight"], "limit": limit,
                     "first_fit_index": first_fit_index,
                     "box_mismatch": (rule == "first_fit"
                                      and target != first_fit_index),
                     "duplicate": False, "also_rejected": False,
                     "was_rejected": iid in rejected_set})

    for item in data["items"]:
        iid = item["id"]
        w = item["weight"]
        fragile = item.get("fragile", False)

        if w > limit:
            do_reject(iid, w, fragile)
            continue

        if fragile:
            boxes.append({"items": [], "weight": 0, "fragile": True})
            target = len(boxes) - 1
            emit("M-APP", "BOX.OPENED", "c-5", level="INFO",
                 req=["REQ-0003"],
                 detail={"box_index": target, "reason": "fragile_solo",
                         "limit": limit, "for_item_rejected": False})
            do_place(iid, w, True, "fragile_solo", target, -1)
            if w == limit:
                emit("M-APP", "APP.LIMIT.EXACT", "c-2", level="INFO",
                     req=["REQ-0001"],
                     detail={"id": iid, "box_weight_after": w, "limit": limit})
            emit("M-APP", "BOX.SEALED", "c-6", level="INFO",
                 req=["REQ-0003"],
                 detail={"box_index": target, "fragile": True,
                         "items_count": 1})
            continue

        first_fit_index = -1
        target = -1
        for i, b in enumerate(boxes):
            if not b["fragile"] and b["weight"] + w <= limit:
                first_fit_index = i
                target = i
                break

        if target == -1:
            boxes.append({"items": [], "weight": 0, "fragile": False})
            target = len(boxes) - 1
            rule = "new_box"
            emit("M-APP", "BOX.OPENED", "c-3", level="INFO",
                 req=["REQ-0002"],
                 detail={"box_index": target, "reason": "first_fit_full",
                         "limit": limit, "for_item_rejected": False})
        else:
            rule = "first_fit"

        do_place(iid, w, False, rule, target, first_fit_index)
        if boxes[target]["weight"] == limit:
            emit("M-APP", "APP.LIMIT.EXACT", "c-2", level="INFO",
                 req=["REQ-0001"],
                 detail={"id": iid, "box_weight_after": limit, "limit": limit})

    accounted = (len(placed_ids) + len(rejected_ids) == len(data["items"])
                 and len(placed_ids) == len(set(placed_ids))
                 and len(rejected_ids) == len(set(rejected_ids))
                 and not (set(placed_ids) & set(rejected_ids)))

    emit("M-APP", "RUN.SUMMARY", "c-9", level="INFO",
         req=["REQ-0005"],
         detail={"total_items": len(data["items"]),
                 "placed_count": len(placed_ids),
                 "rejected_count": len(rejected_ids),
                 "accounted": accounted})

    weights_ok = all(b["weight"] <= limit for b in boxes)
    emit("M-APP", "APP.WEIGHTS.OK", "c-1", level="INFO",
         req=["REQ-0001"],
         detail={"status": "ok" if weights_ok else "bad",
                 "boxes": len(boxes), "limit": limit})

    return {"boxes": [b["items"] for b in boxes], "rejected": rejected}

# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи packing</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes>APP.BOX.OPEN APP.ITEM.PLACED APP.ITEM.REJECTED APP.ITEM.SETTLED</log-codes>
# </module-contract>
from src.log import emit


def solve(data: dict) -> dict:
    limit = data["limit"]
    boxes = []  # {"total": вес, "fragile": bool, "items": [id]}
    rejected = []
    counter = [0]

    def next_cid():
        counter[0] += 1
        return "c-%d" % counter[0]

    for item in data["items"]:
        cid = next_cid()
        iid = item["id"]
        w = item["weight"]
        fragile = item.get("fragile", False)
        seen_before = any(iid in b["items"] for b in boxes) or iid in rejected

        # REQ-0004: слишком тяжёлый — в rejected, даже если хрупкий
        if w > limit:
            emit("M-APP", "APP.ITEM.REJECTED", cid, level="INFO",
                 req=["REQ-0004", "REQ-0005"],
                 detail={"item": iid, "weight": w, "reason": "too_heavy",
                         "limit": limit, "item_seen_before": seen_before})
            emit("M-APP", "APP.ITEM.SETTLED", cid, level="INFO",
                 req=["REQ-0005"],
                 detail={"item": iid, "outcome": "rejected"})
            rejected.append(iid)
            continue

        # REQ-0003: хрупкий — всегда новая коробка
        if fragile:
            emit("M-APP", "APP.BOX.OPEN", cid, level="INFO",
                 req=["REQ-0003"],
                 detail={"box": len(boxes) + 1, "limit": limit})
            boxes.append({"total": w, "fragile": True, "items": [iid]})
            emit("M-APP", "APP.ITEM.PLACED", cid, level="INFO",
                 req=["REQ-0003", "REQ-0001", "REQ-0005"],
                 detail={"item": iid, "box": len(boxes), "weight": w,
                         "fragile": True, "box_total": w, "limit": limit,
                         "reused_box": False, "earlier_box_had_room": False,
                         "box_has_fragile": False,
                         "item_seen_before": seen_before})
            emit("M-APP", "APP.ITEM.SETTLED", cid, level="INFO",
                 req=["REQ-0005"],
                 detail={"item": iid, "outcome": "placed"})
            continue

        # REQ-0002: обычный — в первую подходящую коробку
        chosen = None
        for idx, b in enumerate(boxes):
            if b["fragile"]:
                continue
            if b["total"] + w <= limit:
                chosen = idx
                break
        if chosen is None:
            # ни одна ранее открытая обычная коробка не помещает этот товар
            emit("M-APP", "APP.BOX.OPEN", cid, level="INFO",
                 req=["REQ-0002"],
                 detail={"box": len(boxes) + 1, "limit": limit})
            boxes.append({"total": w, "fragile": False, "items": [iid]})
            box_no = len(boxes)
            reused = False
            box_total = w
        else:
            boxes[chosen]["total"] += w
            boxes[chosen]["items"].append(iid)
            box_no = chosen + 1
            reused = True
            box_total = boxes[chosen]["total"]
        emit("M-APP", "APP.ITEM.PLACED", cid, level="INFO",
             req=["REQ-0001", "REQ-0002", "REQ-0005"],
             detail={"item": iid, "box": box_no, "weight": w,
                     "fragile": False, "box_total": box_total,
                     "limit": limit, "reused_box": reused,
                     "earlier_box_had_room": False,
                     "box_has_fragile": False,
                     "item_seen_before": seen_before})
        emit("M-APP", "APP.ITEM.SETTLED", cid, level="INFO",
             req=["REQ-0005"],
             detail={"item": iid, "outcome": "placed"})

    return {
        "boxes": [b["items"] for b in boxes],
        "rejected": rejected,
    }

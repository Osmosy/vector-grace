# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи packing</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes>APP.BOX.OPEN APP.BOX.WEIGHT APP.ITEM.PLACED APP.ITEM.REJECTED</log-codes>
# </module-contract>
def solve(data: dict) -> dict:
    from src.log import emit

    limit = data["limit"]
    boxes = []          # [вес, [id...], closed]
    rejected = []

    for item in data["items"]:
        iid = item["id"]
        w = item["weight"]
        fragile = item.get("fragile", False)

        if w > limit:
            emit("M-APP", "APP.ITEM.REJECTED", "c-6", level="INFO",
                 req=["REQ-0004", "REQ-0005"],
                 detail={"item": iid, "reason": "OVER_LIMIT", "weight": w, "limit": limit})
            rejected.append(iid)
            continue

        if fragile:
            box_no = len(boxes) + 1
            boxes.append([w, [iid], True])
            emit("M-APP", "APP.BOX.OPEN", "c-5", level="INFO",
                 req=["REQ-0003"],
                 detail={"box": box_no, "reason": "FRAGILE", "for_item": iid})
            emit("M-APP", "APP.ITEM.PLACED", "c-5", level="INFO",
                 req=["REQ-0003", "REQ-0005"],
                 detail={"item": iid, "box": box_no, "fragile": True, "weight": w})
            emit("M-APP", "APP.BOX.WEIGHT", "c-1", level="INFO",
                 req=["REQ-0001"],
                 detail={"box": box_no, "weight": w, "limit": limit, "item": iid})
            continue

        target = None
        for i, b in enumerate(boxes):
            if b[2]:
                continue
            if b[0] + w <= limit:
                target = i
                break

        if target is None:
            box_no = len(boxes) + 1
            boxes.append([w, [iid], False])
            emit("M-APP", "APP.BOX.OPEN", "c-4", level="INFO",
                 req=["REQ-0002"],
                 detail={"box": box_no, "reason": "NO_FIT", "for_item": iid})
        else:
            box_no = target + 1

        idx = target if target is not None else len(boxes) - 1
        boxes[idx][0] += w
        boxes[idx][1].append(iid)
        emit("M-APP", "APP.ITEM.PLACED", "c-3", level="INFO",
             req=["REQ-0002", "REQ-0005"],
             detail={"item": iid, "box": box_no, "fragile": False, "weight": w})
        emit("M-APP", "APP.BOX.WEIGHT", "c-1", level="INFO",
             req=["REQ-0001"],
             detail={"box": box_no, "weight": boxes[idx][0], "limit": limit, "item": iid})

    return {
        "boxes": [b[1] for b in boxes],
        "rejected": rejected,
    }

# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи packing</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes>BOX.CLOSE BOX.OPEN BOX.PUT ITEM.DONE ITEM.REJECT</log-codes>
# </module-contract>
from src.log import emit


def solve(data: dict) -> dict:
    limit = data["limit"]
    boxes = []
    rejected = []

    for item in data["items"]:
        iid = item["id"]
        weight = item["weight"]
        fragile = bool(item.get("fragile", False))

        if weight > limit:
            emit("M-APP", "ITEM.REJECT", "c-1", level="INFO",
                 req=["REQ-0004", "REQ-0005"],
                 detail={"id": iid, "weight": weight, "reason": "overweight",
                         "limit": limit, "fragile": fragile})
            rejected.append(iid)
            emit("M-APP", "ITEM.DONE", "c-1", level="INFO",
                 req=["REQ-0004", "REQ-0005"],
                 detail={"id": iid, "outcome": "rejected", "occurrences": 1})
            continue

        if fragile:
            box_index = len(boxes)
            emit("M-APP", "BOX.OPEN", "c-1", level="INFO",
                 req=["REQ-0003"],
                 detail={"box_index": box_index, "reason": "fragile",
                         "item_fragile": True, "item_id": iid, "limit": limit})
            boxes.append({"items": [iid], "weight": weight, "fragile": True})
            emit("M-APP", "BOX.PUT", "c-1", level="INFO",
                 req=["REQ-0001", "REQ-0003", "REQ-0005"],
                 detail={"id": iid, "weight": weight, "fragile": True,
                         "box_index": box_index, "box_total": weight,
                         "reused_existing": False, "existing_fit_available": False,
                         "box_opened_for": "fragile", "limit": limit})
            emit("M-APP", "BOX.CLOSE", "c-1", level="INFO",
                 req=["REQ-0003"],
                 detail={"box_index": box_index, "reason": "fragile",
                         "items_count": 1, "box_total": weight, "limit": limit})
            emit("M-APP", "ITEM.DONE", "c-1", level="INFO",
                 req=["REQ-0005"],
                 detail={"id": iid, "outcome": "boxed", "occurrences": 1})
            continue

        target = None
        existing_fit_available = False
        for idx, box in enumerate(boxes):
            if not box["fragile"] and box["weight"] + weight <= limit:
                existing_fit_available = True
                target = idx
                break

        if target is None:
            box_index = len(boxes)
            emit("M-APP", "BOX.OPEN", "c-1", level="INFO",
                 req=["REQ-0002"],
                 detail={"box_index": box_index, "reason": "no_fit_for_regular",
                         "item_fragile": False, "item_id": iid, "limit": limit})
            boxes.append({"items": [iid], "weight": weight, "fragile": False})
            reused_existing = False
        else:
            box_index = target
            box = boxes[box_index]
            box["items"].append(iid)
            box["weight"] += weight
            reused_existing = True

        total = boxes[box_index]["weight"]
        emit("M-APP", "BOX.PUT", "c-1", level="INFO",
             req=["REQ-0001", "REQ-0002", "REQ-0005"],
             detail={"id": iid, "weight": weight, "fragile": False,
                     "box_index": box_index, "box_total": total,
                     "reused_existing": reused_existing,
                     "existing_fit_available": existing_fit_available,
                     "box_opened_for": "regular", "limit": limit})
        emit("M-APP", "ITEM.DONE", "c-1", level="INFO",
             req=["REQ-0005"],
             detail={"id": iid, "outcome": "boxed", "occurrences": 1})

    return {"boxes": [box["items"] for box in boxes], "rejected": rejected}

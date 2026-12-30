# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи packing</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes>APP.BOX.CLOSED APP.BOX.OPEN APP.DONE APP.FIT.CHECK APP.PLACE APP.REJECT</log-codes>
# </module-contract>
from src.log import emit


def solve(data: dict) -> dict:
    limit = data["limit"]
    boxes = []  # {"ids": [...], "weight": int, "fragile": bool}
    rejected = []
    placed = 0

    def place(item, box, fits, alone):
        nonlocal placed
        box["ids"].append(item["id"])
        box["weight"] += item["weight"]
        placed += 1
        emit("M-APP", "APP.PLACE", "C3", level="INFO", req=["REQ-0001", "REQ-0002", "REQ-0005"],
             detail={"item": item["id"], "box": boxes.index(box),
                     "fragile": item.get("fragile", False),
                     "box_weight": box["weight"], "limit": limit,
                     "over": box["weight"] > limit,
                     "fits": fits, "alone": alone,
                     "box_fragile": box["fragile"],
                     "overlimit": False, "duplicate": False})

    for item in data["items"]:
        w = item["weight"]
        fragile = item.get("fragile", False)
        if w > limit:
            emit("M-APP", "APP.REJECT", "C7", level="INFO",
                 req=["REQ-0004", "REQ-0005"],
                 detail={"item": item["id"], "reason": "overweight",
                         "fragile": fragile, "duplicate": False})
            rejected.append(item["id"])
            continue
        if fragile:
            boxes.append({"ids": [], "weight": 0, "fragile": True})
            emit("M-APP", "APP.BOX.OPEN", "C5", level="INFO", req=["REQ-0003"],
                 detail={"box": len(boxes) - 1, "reason": "fragile",
                         "fragile": True, "overlimit": False})
            place(item, boxes[-1], fits=True, alone=True)
        else:
            target = None
            for i, b in enumerate(boxes):
                fits = (not b["fragile"]) and b["weight"] + w <= limit
                emit("M-APP", "APP.FIT.CHECK", "C3", level="INFO",
                     req=["REQ-0002"],
                     detail={"item": item["id"], "box": i, "fits": fits})
                if fits and target is None:
                    target = b
            if target is None:
                boxes.append({"ids": [], "weight": 0, "fragile": False})
                emit("M-APP", "APP.BOX.OPEN", "C4", level="INFO",
                     req=["REQ-0002"],
                     detail={"box": len(boxes) - 1, "reason": "new",
                             "fragile": False, "overlimit": False})
                place(item, boxes[-1], fits=True, alone=False)
            else:
                place(item, target, fits=True, alone=False)

    for i, b in enumerate(boxes):
        emit("M-APP", "APP.BOX.CLOSED", "C2", level="INFO", req=["REQ-0001"],
             detail={"box": i, "weight": b["weight"], "limit": limit,
                     "over": b["weight"] > limit})

    total = len(data["items"])
    accounted = placed + len(rejected)
    emit("M-APP", "APP.DONE", "C9", level="INFO", req=["REQ-0005"],
         detail={"total": total, "placed": placed,
                 "rejected": len(rejected), "accounted": accounted,
                 "unaccounted": total - accounted})

    return {"boxes": [b["ids"] for b in boxes], "rejected": rejected}

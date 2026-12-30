<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 4206, "completion_tokens": 1439, "total_tokens": 5645, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 203}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0013504, "allowance": 0.0013504, "tokens": {"input": 4206, "output": 1439, "reasoning": 203, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from src.log import emit


def solve(data: dict) -> dict:
    limit = data["limit"]
    boxes = []  # {"ids": [...], "weight": int, "fragile": bool}
    rejected = []
    placed = 0

    def box_index(box):
        return boxes.index(box)

    def place(item, box, fits, alone):
        nonlocal placed
        box["ids"].append(item["id"])
        box["weight"] += item["weight"]
        placed += 1
        emit("M-APP", "APP.PLACE", "c3", level="INFO", req=["REQ-0002", "REQ-0005"],
             detail={"item": item["id"], "box": box_index(box),
                     "fragile": item.get("fragile", False),
                     "box_weight": box["weight"], "fits": fits,
                     "alone": alone, "box_fragile": box["fragile"],
                     "overlimit": False, "duplicate": False})

    for item in data["items"]:
        w = item["weight"]
        fragile = item.get("fragile", False)
        if w > limit:
            emit("M-APP", "APP.REJECT", "c7", level="INFO", req=["REQ-0004", "REQ-0005"],
                 detail={"item": item["id"], "reason": "overweight",
                         "fragile": fragile, "duplicate": False})
            rejected.append(item["id"])
            continue
        if fragile:
            boxes.append({"ids": [], "weight": 0, "fragile": True})
            emit("M-APP", "APP.BOX.OPEN", "c5", level="INFO", req=["REQ-0003"],
                 detail={"box": len(boxes) - 1, "reason": "fragile",
                         "fragile": True, "overlimit": False})
            place(item, boxes[-1], fits=True, alone=True)
        else:
            target = None
            for i, b in enumerate(boxes):
                fits = (not b["fragile"]) and b["weight"] + w <= limit
                emit("M-APP", "APP.FIT.CHECK", "c3", level="INFO", req=["REQ-0002"],
                     detail={"item": item["id"], "box": i, "fits": fits})
                if fits and target is None:
                    target = b
            if target is None:
                boxes.append({"ids": [], "weight": 0, "fragile": False})
                emit("M-APP", "APP.BOX.OPEN", "c4", level="INFO", req=["REQ-0002"],
                     detail={"box": len(boxes) - 1, "reason": "new",
                             "fragile": False, "overlimit": False})
                place(item, boxes[-1], fits=True, alone=False)
            else:
                place(item, target, fits=True, alone=False)

    for i, b in enumerate(boxes):
        emit("M-APP", "APP.BOX.CLOSED", "c2", level="INFO", req=["REQ-0001"],
             detail={"box": i, "weight": b["weight"]})

    total = len(data["items"])
    accounted = placed + len(rejected)
    emit("M-APP", "APP.DONE", "c9", level="INFO", req=["REQ-0005"],
         detail={"total": total, "placed": placed, "rejected": len(rejected),
                 "accounted": accounted, "unaccounted": total - accounted})

    return {"boxes": [b["ids"] for b in boxes], "rejected": rejected}
>>>

<<<FILE scenario.json
[
  {"limit": 10, "items": [{"id": "a", "weight": 4, "fragile": false}, {"id": "b", "weight": 6, "fragile": false}]},
  {"limit": 10, "items": [{"id": "a", "weight": 4, "fragile": false}, {"id": "b", "weight": 6, "fragile": false}, {"id": "f", "weight": 5, "fragile": false}]},
  {"limit": 10, "items": [{"id": "e", "weight": 3, "fragile": true}, {"id": "g", "weight": 2, "fragile": false}, {"id": "h", "weight": 7, "fragile": true}]},
  {"limit": 10, "items": [{"id": "c", "weight": 11, "fragile": false}, {"id": "d", "weight": 12, "fragile": true}, {"id": "a", "weight": 10, "fragile": false}]},
  {"limit": 10, "items": [{"id": "a", "weight": 4, "fragile": false}, {"id": "b", "weight": 6, "fragile": false}, {"id": "c", "weight": 11, "fragile": false}, {"id": "d", "weight": 12, "fragile": true}, {"id": "e", "weight": 3, "fragile": true}, {"id": "f", "weight": 5, "fragile": false}]},
  {"limit": 5, "items": [{"id": "x", "weight": 6, "fragile": false}, {"id": "y", "weight": 5, "fragile": false}, {"id": "z", "weight": 5, "fragile": false}]},
  {"limit": 10, "items": []}
]
>>>

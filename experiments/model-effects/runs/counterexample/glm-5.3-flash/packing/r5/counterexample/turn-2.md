<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 3541, "completion_tokens": 1271, "total_tokens": 4812, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 136}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00116665, "allowance": 0.00116665, "tokens": {"input": 3541, "output": 1271, "reasoning": 136, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
def solve(data: dict) -> dict:
    from src.log import emit

    limit = data["limit"]
    boxes = []          # список [вес, [id...], closed]
    rejected = []

    for item in data["items"]:
        iid = item["id"]
        w = item["weight"]
        fragile = item.get("fragile", False)

        if w > limit:
            emit("M-APP", "APP.ITEM.REJECTED", "c-6", level="INFO",
                 req=["REQ-0004", "REQ-0005", "REQ-0007"],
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
                 detail={"item": iid, "box": box_no, "fragile": True})
            emit("M-APP", "APP.BOX.WEIGHT", "c-1", level="INFO",
                 req=["REQ-0001"],
                 detail={"box": box_no, "weight": w, "limit": limit})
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
                 detail={"box": box_no, "reason": "NO_FIT"})
        else:
            box_no = target + 1

        boxes[target if target is not None else len(boxes) - 1][0] += w
        boxes[target if target is not None else len(boxes) - 1][1].append(iid)
        emit("M-APP", "APP.ITEM.PLACED", "c-3", level="INFO",
             req=["REQ-0002", "REQ-0005"],
             detail={"item": iid, "box": box_no, "fragile": False})
        emit("M-APP", "APP.BOX.WEIGHT", "c-1", level="INFO",
             req=["REQ-0001"],
             detail={"box": box_no, "weight": boxes[target if target is not None else len(boxes) - 1][0], "limit": limit})

    return {
        "boxes": [b[1] for b in boxes],
        "rejected": rejected,
    }
>>>

<<<FILE scenario.json
[
  {"limit": 10, "items": [{"id": "a", "weight": 4, "fragile": false}, {"id": "b", "weight": 4, "fragile": false}, {"id": "c", "weight": 5, "fragile": false}]},
  {"limit": 10, "items": [{"id": "a", "weight": 9, "fragile": false}, {"id": "c", "weight": 4, "fragile": false}]},
  {"limit": 10, "items": [{"id": "a", "weight": 4, "fragile": false}, {"id": "f", "weight": 5, "fragile": true}, {"id": "b", "weight": 4, "fragile": false}]},
  {"limit": 10, "items": [{"id": "a", "weight": 4, "fragile": false}, {"id": "heavy", "weight": 12, "fragile": false}]},
  {"limit": 10, "items": [{"id": "a", "weight": 4, "fragile": false}, {"id": "heavyf", "weight": 12, "fragile": true}]},
  {"limit": 10, "items": [{"id": "a", "weight": 4, "fragile": false}, {"id": "b", "weight": 4, "fragile": false}, {"id": "f", "weight": 5, "fragile": true}, {"id": "heavy", "weight": 12, "fragile": false}]},
  {"limit": 10, "items": [{"id": "x", "weight": 10, "fragile": false}, {"id": "y", "weight": 10, "fragile": false}]},
  {"limit": 10, "items": [{"id": "f", "weight": 10, "fragile": true}, {"id": "b", "weight": 3, "fragile": false}]}
]
>>>

<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 4269, "completion_tokens": 2096, "total_tokens": 6365, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 286}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00168835, "allowance": 0.00168835, "tokens": {"input": 4269, "output": 2096, "reasoning": 286, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from src.log import emit


def solve(data: dict) -> dict:
    limit = data["limit"]
    boxes = []          # список {"items": [...], "weight": int, "locked": bool}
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
            box = {"items": [iid], "weight": w, "locked": True}
            boxes.append(box)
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
        for idx, box in enumerate(boxes):
            if box["locked"]:
                emit("M-APP", "APP.BOX.SKIPPED", "c-1", level="INFO",
                     req=["REQ-0003"],
                     detail={"box": idx + 1, "item": iid, "reason": "locked"})
                continue
            if box["weight"] + w <= limit:
                target = box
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
                 detail={"item": iid, "box": boxes.index(target) + 1,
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
        n_fragile = sum(1 for _ in box["items"]) if box["locked"] else 0
        fragile_alone = box["locked"] and len(box["items"]) == 1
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
>>>

<<<FILE scenario.json
[
  {"limit": 10, "items": [{"id": "a", "weight": 4, "fragile": false}]},
  {"limit": 10, "items": [{"id": "a", "weight": 4, "fragile": false}, {"id": "b", "weight": 6, "fragile": false}]},
  {"limit": 10, "items": [{"id": "a", "weight": 4, "fragile": false}, {"id": "b", "weight": 6, "fragile": false}, {"id": "c", "weight": 3, "fragile": false}]},
  {"limit": 10, "items": [{"id": "a", "weight": 6, "fragile": false}, {"id": "b", "weight": 6, "fragile": false}, {"id": "c", "weight": 4, "fragile": false}]},
  {"limit": 10, "items": [{"id": "f", "weight": 3, "fragile": true}, {"id": "b", "weight": 4, "fragile": false}]},
  {"limit": 10, "items": [{"id": "a", "weight": 4, "fragile": false}, {"id": "f", "weight": 3, "fragile": true}, {"id": "b", "weight": 4, "fragile": false}]},
  {"limit": 10, "items": [{"id": "heavy", "weight": 12, "fragile": false}, {"id": "a", "weight": 4, "fragile": false}]},
  {"limit": 10, "items": [{"id": "fh", "weight": 11, "fragile": true}, {"id": "a", "weight": 4, "fragile": false}]},
  {"limit": 10, "items": [{"id": "a", "weight": 4, "fragile": false}, {"id": "f", "weight": 3, "fragile": true}, {"id": "b", "weight": 6, "fragile": false}, {"id": "heavy", "weight": 15, "fragile": false}, {"id": "fh", "weight": 20, "fragile": true}, {"id": "c", "weight": 4, "fragile": false}]},
  {"limit": 10, "items": [{"id": "a", "weight": 10, "fragile": false}, {"id": "b", "weight": 1, "fragile": false}]}
]
>>>

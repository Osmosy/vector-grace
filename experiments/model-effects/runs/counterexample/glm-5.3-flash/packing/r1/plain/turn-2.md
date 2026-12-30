<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 2662, "completion_tokens": 1464, "total_tokens": 4126, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 99}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0011313, "allowance": 0.0011313, "tokens": {"input": 2662, "output": 1464, "reasoning": 99, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from src.log import emit


def solve(data: dict) -> dict:
    limit = data["limit"]
    boxes = []  # each: {"items": [...], "weight": int, "fragile": bool}
    rejected = []
    placed_ids = []
    rejected_ids = []

    for item in data["items"]:
        iid = item["id"]
        w = item["weight"]
        fragile = item.get("fragile", False)

        if w > limit:
            rejected.append(iid)
            rejected_ids.append(iid)
            emit("M-APP", "ITEM.REJECTED", "c-7", level="INFO",
                 req=["REQ-0004", "REQ-0005"],
                 detail={"id": iid, "reason": "over_limit", "fragile": fragile,
                         "weight": w, "limit": limit,
                         "duplicate": False, "also_placed": False})
            continue

        if fragile:
            boxes.append({"items": [iid], "weight": w, "fragile": True})
            placed_ids.append(iid)
            emit("M-APP", "BOX.OPENED", "c-5", level="INFO",
                 req=["REQ-0003"],
                 detail={"box_index": len(boxes) - 1, "reason": "fragile_solo",
                         "limit": limit, "for_item_rejected": False})
            emit("M-APP", "ITEM.PLACED", "c-5", level="INFO",
                 req=["REQ-0001", "REQ-0003", "REQ-0005"],
                 detail={"id": iid, "rule": "fragile_solo", "fragile": True,
                         "box_index": len(boxes) - 1, "box_fragile": True,
                         "box_weight_after": w, "limit": limit,
                         "over_limit": False, "first_fit_index": None,
                         "box_mismatch": False, "duplicate": False,
                         "also_rejected": False})
            emit("M-APP", "BOX.SEALED", "c-6", level="INFO",
                 req=["REQ-0003"],
                 detail={"box_index": len(boxes) - 1, "fragile": True,
                         "items_count": 1})
            continue

        target = None
        first_fit_index = None
        for i, b in enumerate(boxes):
            if not b["fragile"] and b["weight"] + w <= limit:
                if first_fit_index is None:
                    first_fit_index = i
                target = i
                break

        if target is None:
            boxes.append({"items": [iid], "weight": w, "fragile": False})
            target = len(boxes) - 1
            rule = "new_box"
            emit("M-APP", "BOX.OPENED", "c-3", level="INFO",
                 req=["REQ-0002"],
                 detail={"box_index": target, "reason": "first_fit_full",
                         "limit": limit, "for_item_rejected": False})
        else:
            rule = "first_fit"

        b = boxes[target]
        b["items"].append(iid)
        b["weight"] += w
        placed_ids.append(iid)
        emit("M-APP", "ITEM.PLACED", "c-3", level="INFO",
             req=["REQ-0001", "REQ-0002", "REQ-0005"],
             detail={"id": iid, "rule": rule, "fragile": False,
                     "box_index": target, "box_fragile": False,
                     "box_weight_after": b["weight"], "limit": limit,
                     "over_limit": b["weight"] > limit,
                     "first_fit_index": first_fit_index,
                     "box_mismatch": rule == "first_fit" and target != first_fit_index,
                     "duplicate": False, "also_rejected": False})

    accounted = len(placed_ids) + len(rejected_ids) == len(data["items"]) \
        and len(placed_ids) == len(set(placed_ids)) \
        and len(rejected_ids) == len(set(rejected_ids)) \
        and not (set(placed_ids) & set(rejected_ids))

    emit("M-APP", "RUN.SUMMARY", "c-9", level="INFO",
         req=["REQ-0005"],
         detail={"total_items": len(data["items"]),
                 "placed_count": len(placed_ids),
                 "rejected_count": len(rejected_ids),
                 "accounted": accounted})

    return {"boxes": [b["items"] for b in boxes], "rejected": rejected}
>>>

<<<FILE scenario.json
[
  {"limit": 10, "items": [
    {"id": "a", "weight": 4, "fragile": false},
    {"id": "b", "weight": 6, "fragile": false},
    {"id": "c", "weight": 3, "fragile": false},
    {"id": "d", "weight": 10, "fragile": false},
    {"id": "e", "weight": 2, "fragile": false}
  ]},
  {"limit": 10, "items": [
    {"id": "f", "weight": 5, "fragile": true},
    {"id": "g", "weight": 5, "fragile": true},
    {"id": "h", "weight": 3, "fragile": false}
  ]},
  {"limit": 5, "items": [
    {"id": "i", "weight": 7, "fragile": false},
    {"id": "j", "weight": 9, "fragile": true},
    {"id": "k", "weight": 5, "fragile": false},
    {"id": "l", "weight": 4, "fragile": false}
  ]},
  {"limit": 8, "items": [
    {"id": "m", "weight": 3, "fragile": false},
    {"id": "n", "weight": 4, "fragile": true},
    {"id": "o", "weight": 4, "fragile": false},
    {"id": "p", "weight": 1, "fragile": false}
  ]}
]
>>>


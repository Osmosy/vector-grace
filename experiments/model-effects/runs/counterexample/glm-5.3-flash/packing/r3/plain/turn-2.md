<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 2309, "completion_tokens": 1392, "total_tokens": 3701, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 120}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00104235, "allowance": 0.00104235, "tokens": {"input": 2309, "output": 1392, "reasoning": 120, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from src.log import emit


def solve(data: dict) -> dict:
    limit = data["limit"]
    boxes = []          # список списков id
    weights = []        # вес каждой коробки
    closed = set()      # индексы закрытых коробок
    rejected = []
    placed = []
    placed_ids = set()
    rejected_ids = set()

    for item in data["items"]:
        iid = item["id"]
        w = item["weight"]
        fragile = item.get("fragile", False)

        if w > limit:
            rejected.append(iid)
            rejected_ids.add(iid)
            emit("M-APP", "APP.ITEM.REJECTED", "c-7", level="INFO",
                 req=["REQ-0004"], detail={"id": iid, "weight": w,
                                           "reason": "over_limit", "fragile": fragile})
            continue

        if fragile:
            boxes.append([iid])
            weights.append(w)
            idx = len(boxes) - 1
            closed.add(idx)
            placed.append(iid)
            placed_ids.add(iid)
            emit("M-APP", "APP.BOX.OPEN", "c-5", level="INFO",
                 req=["REQ-0003"], detail={"reason": "fragile", "for_item": iid,
                                           "box_index": idx})
            emit("M-APP", "APP.ITEM.PLACED", "c-5", level="INFO",
                 req=["REQ-0003"], detail={"id": iid, "fragile": True,
                                           "box_index": idx, "box_total": w})
            emit("M-APP", "APP.BOX.CLOSED", "c-6", level="INFO",
                 req=["REQ-0003"], detail={"box_index": idx, "reason": "fragile",
                                           "for_item": iid})
            continue

        target = None
        for i, bw in enumerate(weights):
            if i not in closed and bw + w <= limit:
                target = i
                break

        if target is not None:
            boxes[target].append(iid)
            weights[target] += w
            placed.append(iid)
            placed_ids.add(iid)
            emit("M-APP", "APP.ITEM.PLACED", "c-3", level="INFO",
                 req=["REQ-0001", "REQ-0002"],
                 detail={"id": iid, "fragile": False, "box_index": target,
                         "box_total": weights[target]})
        else:
            boxes.append([iid])
            weights.append(w)
            idx = len(boxes) - 1
            placed.append(iid)
            placed_ids.add(iid)
            emit("M-APP", "APP.BOX.OPEN", "c-4", level="INFO",
                 req=["REQ-0002"], detail={"reason": "no_fit", "for_item": iid,
                                           "box_index": idx})
            emit("M-APP", "APP.ITEM.PLACED", "c-4", level="INFO",
                 req=["REQ-0001", "REQ-0002"],
                 detail={"id": iid, "fragile": False, "box_index": idx,
                         "box_total": w})

    all_ids = [it["id"] for it in data["items"]]
    duplicates = len(all_ids) - len(set(all_ids))
    intersection = len(placed_ids & rejected_ids)
    emit("M-APP", "APP.SUMMARY", "c-9", level="INFO",
         req=["REQ-0005"],
         detail={"placed": len(placed), "rejected": len(rejected),
                 "placed_plus_rejected": len(placed) + len(rejected),
                 "items_count": len(all_ids),
                 "duplicate_ids": duplicates,
                 "intersection_placed_rejected": intersection})

    return {"boxes": boxes, "rejected": rejected}
>>>

<<<FILE scenario.json
[
  {"limit": 10, "items": [
    {"id": "a", "weight": 4, "fragile": false},
    {"id": "b", "weight": 4, "fragile": false},
    {"id": "c", "weight": 2, "fragile": false}
  ]},

  {"limit": 10, "items": [
    {"id": "exact", "weight": 10, "fragile": false}
  ]},

  {"limit": 10, "items": [
    {"id": "x1", "weight": 6, "fragile": false},
    {"id": "x2", "weight": 6, "fragile": false},
    {"id": "x3", "weight": 3, "fragile": false}
  ]},

  {"limit": 10, "items": [
    {"id": "f1", "weight": 3, "fragile": true},
    {"id": "o1", "weight": 5, "fragile": false}
  ]},

  {"limit": 10, "items": [
    {"id": "heavy", "weight": 11, "fragile": false}
  ]},

  {"limit": 10, "items": [
    {"id": "hfrag", "weight": 12, "fragile": true},
    {"id": "ok", "weight": 5, "fragile": false}
  ]},

  {"limit": 10, "items": [
    {"id": "m1", "weight": 5, "fragile": false},
    {"id": "m2", "weight": 7, "fragile": false},
    {"id": "m3", "weight": 4, "fragile": false},
    {"id": "m4", "weight": 10, "fragile": false},
    {"id": "m5", "weight": 15, "fragile": true}
  ]}
]
>>>

<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 3291, "completion_tokens": 1599, "total_tokens": 4890, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 461}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00129315, "allowance": 0.00129315, "tokens": {"input": 3291, "output": 1599, "reasoning": 461, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
def solve(data: dict) -> dict:
    from src.log import emit

    limit = data["limit"]
    boxes = []          # список [вес, [id...]]
    fragile_boxes = set()
    rejected = []
    put_items = []

    def corr_for(req):
        return {
            "REQ-0001": "C1",
            "REQ-0002": "C2",
            "REQ-0003": "C4",
            "REQ-0004": "C5",
            "REQ-0005": "C6",
        }[req]

    def open_box(reason, item=None, item_over_limit=False, reqs=None):
        idx = len(boxes)
        boxes.append([0, []])
        detail = {"box": idx, "reason": reason, "limit": limit,
                  "item_over_limit": item_over_limit}
        if item is not None:
            detail["item"] = item
        for r in reqs or ["REQ-0002", "REQ-0003"]:
            emit("M-APP", "APP.BOX.OPEN", corr_for(r), level="INFO",
                 req=[r], detail=dict(detail))
        return idx

    def put(idx, item, weight, fragile, reqs):
        boxes[idx][0] += weight
        boxes[idx][1].append(item["id"])
        total = boxes[idx][0]
        dup = item["id"] in put_items
        put_items.append(item["id"])
        detail = {
            "box": idx,
            "item": item["id"],
            "weight": weight,
            "fragile": fragile,
            "box_total": total,
            "limit": limit,
            "first_fit_violation": False,
            "box_is_fresh": fragile,
            "box_total_eq_weight": fragile and total == weight,
            "after_fragile": idx in fragile_boxes and not fragile,
            "after_open_no_fit": False,
            "over_limit": total > limit,
            "duplicate_item": dup,
        }
        for r in reqs:
            emit("M-APP", "APP.BOX.PUT", corr_for(r), level="INFO",
                 req=[r], detail=dict(detail))

    for item in data["items"]:
        w = item["weight"]
        fragile = item.get("fragile", False)

        if w > limit:
            emit("M-APP", "APP.ITEM.REJECT", "C5", level="INFO",
                 req=["REQ-0004", "REQ-0005"],
                 detail={"item": item["id"], "weight": w,
                         "reason": "over_limit", "limit": limit})
            rejected.append(item["id"])
            continue

        if fragile:
            idx = open_box("fragile", item=item["id"], reqs=["REQ-0003"])
            fragile_boxes.add(idx)
            put(idx, item, w, True, ["REQ-0003", "REQ-0001", "REQ-0005"])
            continue

        chosen = None
        for i, (tw, ids) in enumerate(boxes):
            if i in fragile_boxes:
                continue
            if tw + w <= limit:
                chosen = i
                break
        if chosen is None:
            idx = open_box("no_fit", item=item["id"], reqs=["REQ-0002"])
            put(idx, item, w, False, ["REQ-0002", "REQ-0001", "REQ-0005"])
        else:
            put(chosen, item, w, False, ["REQ-0002", "REQ-0001", "REQ-0005"])

    return {"boxes": [ids for _, ids in boxes], "rejected": rejected}
>>>

<<<FILE scenario.json
[
  {
    "limit": 10,
    "items": [
      {"id": "a", "weight": 4, "fragile": false},
      {"id": "b", "weight": 6, "fragile": false},
      {"id": "c", "weight": 3, "fragile": false}
    ]
  },
  {
    "limit": 10,
    "items": [
      {"id": "f", "weight": 5, "fragile": true},
      {"id": "g", "weight": 5, "fragile": false},
      {"id": "h", "weight": 2, "fragile": true}
    ]
  },
  {
    "limit": 10,
    "items": [
      {"id": "heavy", "weight": 11, "fragile": false},
      {"id": "heavyf", "weight": 12, "fragile": true},
      {"id": "ok", "weight": 10, "fragile": false}
    ]
  },
  {
    "limit": 7,
    "items": [
      {"id": "x", "weight": 5, "fragile": false},
      {"id": "y", "weight": 5, "fragile": false},
      {"id": "z", "weight": 2, "fragile": false},
      {"id": "q", "weight": 7, "fragile": false}
    ]
  },
  {
    "limit": 10,
    "items": []
  }
]
>>>

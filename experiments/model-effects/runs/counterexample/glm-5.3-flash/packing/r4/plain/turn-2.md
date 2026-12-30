<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 2213, "completion_tokens": 1945, "total_tokens": 4158, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 773}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00130445, "allowance": 0.00130445, "tokens": {"input": 2213, "output": 1945, "reasoning": 773, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
```python
<<<FILE src/app.py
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
>>>
```

```json
<<<FILE scenario.json
[
  {
    "limit": 10,
    "items": [
      {"id": "a", "weight": 4, "fragile": false},
      {"id": "b", "weight": 6, "fragile": false},
      {"id": "c", "weight": 5, "fragile": false},
      {"id": "d", "weight": 11, "fragile": false},
      {"id": "e", "weight": 3, "fragile": true},
      {"id": "f", "weight": 2, "fragile": false},
      {"id": "g", "weight": 9, "fragile": false}
    ]
  },
  {
    "limit": 5,
    "items": [
      {"id": "h", "weight": 7, "fragile": true},
      {"id": "i", "weight": 5, "fragile": false},
      {"id": "j", "weight": 5, "fragile": false},
      {"id": "k", "weight": 1, "fragile": true}
    ]
  }
]
>>>
```

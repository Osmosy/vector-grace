<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 1802, "completion_tokens": 1192, "total_tokens": 2994, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 277}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0008663, "allowance": 0.0008663, "tokens": {"input": 1802, "output": 1192, "reasoning": 277, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
```python
# src/app.py
from src.log import emit


def solve(data: dict) -> dict:
    limit = data["limit"]
    boxes = []  # список [вес, [ids], fragile]
    rejected = []

    for item in data["items"]:
        iid = item["id"]
        w = item["weight"]
        fragile = item.get("fragile", False)

        if w > limit:
            emit("M-APP", "APP.ITEM.REJECTED", "c-4", level="INFO",
                 req=["REQ-0004"], detail={"id": iid, "weight": w, "limit": limit, "fragile": fragile})
            emit("M-APP", "APP.ITEM.RESOLVED", "c-5", level="INFO",
                 req=["REQ-0005"], detail={"item": iid, "outcome": "rejected"})
            rejected.append(iid)
            continue

        if fragile:
            boxes.append([w, [iid], True])
            emit("M-APP", "APP.BOX.OPENED", "c-3", level="INFO",
                 req=["REQ-0003"], detail={"box": len(boxes) - 1, "reason": "fragile", "item": iid})
            emit("M-APP", "APP.ITEM.PLACED", "c-1", level="INFO",
                 req=["REQ-0001", "REQ-0003"],
                 detail={"id": iid, "box": len(boxes) - 1, "weight": w,
                         "box_weight": w, "fragile": True})
        else:
            target = None
            for i, b in enumerate(boxes):
                if not b[2] and b[0] + w <= limit:
                    target = i
                    break
            if target is None:
                boxes.append([w, [iid], False])
                target = len(boxes) - 1
                emit("M-APP", "APP.BOX.OPENED", "c-2", level="INFO",
                     req=["REQ-0002"], detail={"box": target, "reason": "no_fit", "item": iid})
            b = boxes[target]
            b[0] += w
            b[1].append(iid)
            emit("M-APP", "APP.ITEM.PLACED", "c-1", level="INFO",
                 req=["REQ-0001", "REQ-0002"],
                 detail={"id": iid, "box": target, "weight": w,
                         "box_weight": b[0], "fragile": False})

        emit("M-APP", "APP.ITEM.RESOLVED", "c-5", level="INFO",
             req=["REQ-0005"], detail={"item": iid, "outcome": "placed"})

    for i, b in enumerate(boxes):
        emit("M-APP", "APP.BOX.SEALED", "c-1", level="INFO",
             req=["REQ-0001", "REQ-0003"],
             detail={"box": i, "weight": b[0], "count": len(b[1]), "fragile": b[2]})

    return {"boxes": [b[1] for b in boxes], "rejected": rejected}
```

```json
[
  {"limit": 10, "items": [{"id": "a", "weight": 4, "fragile": false}, {"id": "b", "weight": 6, "fragile": false}, {"id": "c", "weight": 7, "fragile": false}, {"id": "d", "weight": 5, "fragile": true}, {"id": "e", "weight": 3, "fragile": false}, {"id": "f", "weight": 12, "fragile": false}, {"id": "g", "weight": 11, "fragile": true}]},
  {"limit": 5, "items": [{"id": "x", "weight": 5, "fragile": false}, {"id": "y", "weight": 6, "fragile": true}, {"id": "z", "weight": 1, "fragile": false}]},
  {"limit": 10, "items": []}
]
```

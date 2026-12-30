<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 354, "completion_tokens": 751, "total_tokens": 1105, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0004286, "allowance": 0.0004286, "tokens": {"input": 354, "output": 751, "reasoning": 0, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
```python
<<<FILE src/app.py
def solve(data: dict) -> dict:
    limit = data["limit"]
    boxes = []
    rejected = []
    for item in data["items"]:
        wid = item["weight"]
        if wid > limit:
            rejected.append(item["id"])
            continue
        if item.get("fragile"):
            boxes.append([item["id"]])
            continue
        for box in boxes:
            if len(box) == 1:
                continue
            if sum(w for i, w in zip(
                [it for it in data["items"] if it["id"] in box], []
            )) == 0:
                pass
        # simpler: track weights separately
        placed = False
        for idx, box in enumerate(boxes):
            if len(box) == 1:
                continue
            if box_weights[idx] + wid <= limit:
                box.append(item["id"])
                box_weights[idx] += wid
                placed = True
                break
        if not placed:
            boxes.append([item["id"]])
            box_weights.append(wid)
    return {"boxes": boxes, "rejected": rejected}
```
>>>
```python
<<<FILE src/app.py
def solve(data: dict) -> dict:
    limit = data["limit"]
    boxes = []
    weights = []
    rejected = []

    for item in data["items"]:
        wid = item["weight"]
        iid = item["id"]

        if wid > limit:
            rejected.append(iid)
            continue

        if item.get("fragile"):
            boxes.append([iid])
            weights.append(wid)
            continue

        placed = False
        for idx, box in enumerate(boxes):
            if len(box) == 1 and item.get("fragile"):
                continue
            if len(box) == 1:
                # коробка с одним товаром может быть хрупкой — проверим по весу
                pass
            if weights[idx] + wid <= limit and not _is_fragile_box(box, data):
                box.append(iid)
                weights[idx] += wid
                placed = True
                break

        if not placed:
            boxes.append([iid])
            weights.append(wid)

    return {"boxes": boxes, "rejected": rejected}


def _is_fragile_box(box, data):
    fragile_ids = {it["id"] for it in data["items"] if it.get("fragile")}
    return any(i in fragile_ids for i in box)
>>>
```

Исправленный чистый вариант:

```python
<<<FILE src/app.py
def solve(data: dict) -> dict:
    limit = data["limit"]
    boxes = []
    weights = []
    rejected = []
    fragile_ids = {it["id"] for it in data["items"] if it.get("fragile")}

    for item in data["items"]:
        wid = item["weight"]
        iid = item["id"]

        if wid > limit:
            rejected.append(iid)
            continue

        if iid in fragile_ids:
            boxes.append([iid])
            weights.append(wid)
            continue

        placed = False
        for idx, box in enumerate(boxes):
            if any(x in fragile_ids for x in box):
                continue
            if weights[idx] + wid <= limit:
                box.append(iid)
                weights[idx] += wid
                placed = True
                break

        if not placed:
            boxes.append([iid])
            weights.append(wid)

    return {"boxes": boxes, "rejected": rejected}
>>>
```

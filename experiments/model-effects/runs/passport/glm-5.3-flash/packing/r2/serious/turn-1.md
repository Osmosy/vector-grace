<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 459, "completion_tokens": 221, "total_tokens": 680, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00017935, "allowance": 0.00017935, "tokens": {"input": 459, "output": 221, "reasoning": 0, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
def solve(data: dict) -> dict:
    limit = data["limit"]
    boxes = []          # list of [remaining_capacity, is_fragile_locked]
    box_ids = []        # ids per box
    rejected = []

    for item in data["items"]:
        iid = item["id"]
        weight = item["weight"]
        fragile = item.get("fragile", False)

        if weight > limit:
            rejected.append(iid)
            continue

        if fragile:
            boxes.append([limit - weight, True])
            box_ids.append([iid])
            continue

        placed = False
        for i, box in enumerate(boxes):
            if not box[1] and box[0] >= weight:
                box[0] -= weight
                box_ids[i].append(iid)
                placed = True
                break
        if not placed:
            boxes.append([limit - weight, False])
            box_ids.append([iid])

    return {"boxes": box_ids, "rejected": rejected}
>>>
```

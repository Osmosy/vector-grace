<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 443, "completion_tokens": 374, "total_tokens": 817, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00025345, "allowance": 0.00025345, "tokens": {"input": 443, "output": 374, "reasoning": 0, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
```{=html}
<<<FILE src/app.py
def solve(data: dict) -> dict:
    limit = data["limit"]
    boxes = []
    rejected = []
    for item in data["items"]:
        w = item["weight"]
        if w > limit:
            rejected.append(item["id"])
            continue
        if item.get("fragile"):
            boxes.append([item["id"]])
            continue
        for b in boxes:
            if sum(weights_of(data, b)) + w <= limit:
                b.append(item["id"])
                break
        else:
            boxes.append([item["id"]])
    return {"boxes": boxes, "rejected": rejected}

def weights_of(data, ids):
    weights = {i["id"]: i["weight"] for i in data["items"]}
    return [weights[i] for i in ids]
>>>
```

Wait — I should simplify; that helper is clunky. Let me rewrite cleanly:

```{=html}
<<<FILE src/app.py
def solve(data: dict) -> dict:
    limit = data["limit"]
    boxes = []          # list of [total_weight, [ids]]
    rejected = []
    for item in data["items"]:
        wid, w = item["id"], item["weight"]
        if w > limit:
            rejected.append(wid)
            continue
        if item.get("fragile"):
            boxes.append([w, [wid]])
            continue
        for b in boxes:
            if b[0] + w <= limit:
                b[0] += w
                b[1].append(wid)
                break
        else:
            boxes.append([w, [wid]])
    return {"boxes": [b[1] for b in boxes], "rejected": rejected}
>>>
```

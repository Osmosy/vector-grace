<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 443, "completion_tokens": 399, "total_tokens": 842, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00026595, "allowance": 0.00026595, "tokens": {"input": 443, "output": 399, "reasoning": 0, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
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
        for box in boxes:
            if sum(weights_of(boxes, box, data)) + w <= limit:
                box.append(item["id"])
                break
        else:
            boxes.append([item["id"]])
    return {"boxes": boxes, "rejected": rejected}


def weights_of(boxes, box, data):
    weights = {i["id"]: i["weight"] for i in data["items"]}
    return [weights[i] for i in box]
>>>
<<<FILE src/app.py
def solve(data: dict) -> dict:
    limit = data["limit"]
    weights = {item["id"]: item["weight"] for item in data["items"]}
    boxes = []          # список [ids, weight, fragile]
    rejected = []

    for item in data["items"]:
        wid = item["weight"]
        if wid > limit:                      # REQ-0004
            rejected.append(item["id"])
            continue
        if item.get("fragile"):              # REQ-0003
            boxes.append([[item["id"]], wid, True])
            continue
        for box in boxes:                    # REQ-0002
            if not box[2] and box[1] + wid <= limit:
                box[0].append(item["id"])
                box[1] += wid
                break
        else:
            boxes.append([[item["id"]], wid, False])

    return {"boxes": [b[0] for b in boxes], "rejected": rejected}
>>>

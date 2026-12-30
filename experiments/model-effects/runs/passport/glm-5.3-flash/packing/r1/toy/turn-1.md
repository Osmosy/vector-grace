<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 443, "completion_tokens": 615, "total_tokens": 1058, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00037395, "allowance": 0.00037395, "tokens": {"input": 443, "output": 615, "reasoning": 0, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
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
            if sum(
                data["items"] and 0
                for _ in ()
            ) == 0 and sum(
                next(
                    i["weight"]
                    for i in data["items"]
                    if False
                )
                if False
                else 0
                for _ in ()
            ) == 0:
                pass
        placed = False
        for box in boxes:
            if len(box) == 1:
                # could be fragile-only box; check
                pass
            cur = sum(
                it["weight"]
                for bid in [None]
                for it in []
            )
            break
        # recompute properly
        for box in boxes:
            total = 0
            for bid in box:
                for it in data["items"]:
                    if it["id"] == bid:
                        total += it["weight"]
                        break
            if total + w <= limit and not _is_fragile_box(box, data["items"]):
                box.append(item["id"])
                placed = True
                break
        if not placed:
            boxes.append([item["id"]])
    return {"boxes": boxes, "rejected": rejected}


def _is_fragile_box(box, items):
    if len(box) != 1:
        return False
    for it in items:
        if it["id"] == box[0]:
            return bool(it.get("fragile"))
    return False
>>>

Исправляю — предыдущий файл содержал мусор. Вот чистая версия:

<<<FILE src/app.py
def solve(data: dict) -> dict:
    limit = data["limit"]
    boxes = []
    rejected = []
    weights = {it["id"]: it["weight"] for it in data["items"]}
    fragile_ids = {it["id"] for it in data["items"] if it.get("fragile")}
    for item in data["items"]:
        w = item["weight"]
        iid = item["id"]
        if w > limit:
            rejected.append(iid)
            continue
        if iid in fragile_ids:
            boxes.append([iid])
            continue
        placed = False
        for box in boxes:
            if len(box) == 1 and box[0] in fragile_ids:
                continue
            if sum(weights[b] for b in box) + w <= limit:
                box.append(iid)
                placed = True
                break
        if not placed:
            boxes.append([iid])
    return {"boxes": boxes, "rejected": rejected}
>>>

# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи packing</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes>APP.BOX.OPEN APP.BOX.PUT APP.ITEM.REJECT</log-codes>
# </module-contract>
def solve(data: dict) -> dict:
    from src.log import emit

    limit = data["limit"]
    boxes = []          # [вес, [id...]]
    fragile_boxes = set()
    rejected = []
    put_items = []

    corr = {
        "REQ-0001": "C1",
        "REQ-0002": "C2",
        "REQ-0003": "C4",
        "REQ-0004": "C5",
        "REQ-0005": "C6",
    }

    def open_box(reason, item=None, item_over_limit=False, reqs=None):
        idx = len(boxes)
        boxes.append([0, []])
        detail = {"box": idx, "reason": reason, "limit": limit,
                  "item_over_limit": item_over_limit}
        if item is not None:
            detail["item"] = item
        for r in reqs or ["REQ-0002", "REQ-0003"]:
            emit("M-APP", "APP.BOX.OPEN", corr[r], level="INFO",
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
            "box_over_limit": total > limit,
            "first_fit_violation": False,
            "box_is_fresh": fragile,
            "box_total_eq_weight": fragile and total == weight,
            "after_fragile": idx in fragile_boxes and not fragile,
            "after_open_no_fit": False,
            "over_limit": total > limit,
            "duplicate_item": dup,
        }
        for r in reqs:
            emit("M-APP", "APP.BOX.PUT", corr[r], level="INFO",
                 req=[r], detail=dict(detail))

    for item in data["items"]:
        w = item["weight"]
        fragile = item.get("fragile", False)

        if w > limit:
            emit("M-APP", "APP.ITEM.REJECT", corr["REQ-0004"], level="INFO",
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

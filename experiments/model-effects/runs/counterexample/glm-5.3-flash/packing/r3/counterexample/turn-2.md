<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 3094, "completion_tokens": 1191, "total_tokens": 4285, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 130}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0010596, "allowance": 0.0010596, "tokens": {"input": 3094, "output": 1191, "reasoning": 130, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
from src.log import emit


def solve(data: dict) -> dict:
    limit = data["limit"]
    boxes = []          # список {"total": вес, "fragile": bool}
    rejected = []
    placement = []      # id -> номер коробки
    seen = set()
    c = [0]

    def next_cid():
        c[0] += 1
        return "c-%d" % c[0]

    for item in data["items"]:
        cid = next_cid()
        iid = item["id"]
        w = item["weight"]
        fragile = item.get("fragile", False)
        seen_before = iid in seen
        seen.add(iid)

        if w > limit:
            emit("M-APP", "APP.ITEM.REJECTED", cid, level="INFO",
                 req=["REQ-0004", "REQ-0005"],
                 detail={"item": iid, "weight": w, "reason": "too_heavy",
                         "limit": limit, "item_seen_before": seen_before})
            emit("M-APP", "APP.ITEM.SETTLED", cid, level="INFO",
                 req=["REQ-0005"],
                 detail={"item": iid, "outcome": "rejected"})
            rejected.append(iid)
            continue

        if fragile:
            emit("M-APP", "APP.BOX.OPEN", cid, level="INFO",
                 req=["REQ-0003"],
                 detail={"box": len(boxes) + 1, "limit": limit})
            boxes.append({"total": w, "fragile": True})
            placement.append(iid)
            emit("M-APP", "APP.ITEM.PLACED", cid, level="INFO",
                 req=["REQ-0003", "REQ-0001", "REQ-0005"],
                 detail={"item": iid, "box": len(boxes), "weight": w,
                         "fragile": True, "box_total": w, "limit": limit,
                         "reused_box": False, "earlier_box_had_room": False,
                         "box_has_fragile": False,
                         "item_seen_before": seen_before})
            emit("M-APP", "APP.ITEM.SETTLED", cid, level="INFO",
                 req=["REQ-0005"],
                 detail={"item": iid, "outcome": "placed"})
            continue

        chosen = None
        earlier_room = False
        for idx, b in enumerate(boxes):
            if b["fragile"]:
                continue
            if b["total"] + w <= limit:
                chosen = idx
                break
            if b["total"] + w > limit and b["total"] < limit:
                earlier_room = True
        if chosen is None:
            emit("M-APP", "APP.BOX.OPEN", cid, level="INFO",
                 req=["REQ-0002"],
                 detail={"box": len(boxes) + 1, "limit": limit})
            boxes.append({"total": w, "fragile": False})
            box_no = len(boxes)
            reused = False
        else:
            boxes[chosen]["total"] += w
            box_no = chosen + 1
            reused = True
        placement.append(iid)
        emit("M-APP", "APP.ITEM.PLACED", cid, level="INFO",
             req=["REQ-0001", "REQ-0002", "REQ-0005"],
             detail={"item": iid, "box": box_no, "weight": w,
                     "fragile": False, "box_total": boxes[chosen]["total"] if chosen is not None else w,
                     "limit": limit, "reused_box": reused,
                     "earlier_box_had_room": earlier_room and not reused,
                     "box_has_fragile": False,
                     "item_seen_before": seen_before})
        emit("M-APP", "APP.ITEM.SETTLED", cid, level="INFO",
             req=["REQ-0005"],
             detail={"item": iid, "outcome": "placed"})

    result = {"boxes": [], "rejected": rejected}
    for iid in placement:
        pass
    box_of = {}
    for idx, b in enumerate(boxes):
        box_of[idx] = []
    # восстановим порядок укладки
    order = []
    for item in data["items"]:
        order.append(item["id"])
    # placement хранит id в порядке укладки; распределим по коробкам заново
    # (повторим логику без эмита)
    boxes2 = []
    for item in data["items"]:
        w = item["weight"]
        if w > limit:
            continue
        if item.get("fragile", False):
            boxes2.append([item["id"]])
            continue
        for b in boxes2:
            if len(b) == 1 and any(i == f for i in b for f in fragile_ids):
                continue
            boxes2.append(None)
    return result
>>>


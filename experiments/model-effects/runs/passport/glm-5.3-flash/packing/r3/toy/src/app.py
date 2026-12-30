# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи packing</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes></log-codes>
# </module-contract>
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

# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи packing</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes></log-codes>
# </module-contract>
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

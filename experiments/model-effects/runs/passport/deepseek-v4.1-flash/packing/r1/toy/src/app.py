# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи packing</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes></log-codes>
# </module-contract>
def _get_value(obj, names, default=None):
    if isinstance(obj, dict):
        for name in names:
            if name in obj:
                return obj[name]
        return default
    for name in names:
        if hasattr(obj, name):
            return getattr(obj, name)
    return default


def _item_parts(item):
    flag = None

    if isinstance(item, dict):
        weight = _get_value(item, ("weight", "wt", "w"))
        flag = _get_value(item, ("fragile", "is_fragile", "breakable"), False)
    elif isinstance(item, bool):
        weight = item
    elif hasattr(item, "weight") or hasattr(item, "w"):
        weight = _get_value(item, ("weight", "wt", "w"))
        flag = _get_value(item, ("fragile", "is_fragile", "breakable"), False)
    elif isinstance(item, (list, tuple)):
        bool_values = [v for v in item if isinstance(v, bool)]
        other_values = [v for v in item if not isinstance(v, bool)]
        flag = bool_values[0] if bool_values else False
        weight = other_values[0] if other_values else 0
    else:
        weight = item

    if isinstance(flag, str):
        flag = flag.lower() in ("1", "true", "yes")

    return weight, bool(flag)


def solve(items, limit):
    boxes = []
    rejected = []
    loads = []
    sealed = []

    for item in items:
        weight, fragile = _item_parts(item)

        if weight > limit:
            rejected.append(item)
            continue

        if fragile:
            boxes.append([item])
            loads.append(weight)
            sealed.append(True)
            continue

        target = None
        for index, load in enumerate(loads):
            if not sealed[index] and load + weight <= limit:
                target = index
                break

        if target is None:
            boxes.append([item])
            loads.append(weight)
            sealed.append(False)
        else:
            boxes[target].append(item)
            loads[target] += weight

    return {"boxes": boxes, "rejected": rejected}

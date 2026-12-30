<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 513, "completion_tokens": 4016, "total_tokens": 4529, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 256, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 3526, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00244892, "allowance": 0.00146935, "tokens": {"input": 257, "output": 4016, "reasoning": 3526, "cache_read": 256, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE src/app.py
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
>>>

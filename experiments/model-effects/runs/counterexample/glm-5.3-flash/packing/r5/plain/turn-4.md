<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 4831, "completion_tokens": 1901, "total_tokens": 6732, "prompt_tokens_details": {"cached_tokens": 2240}, "completion_tokens_details": {"reasoning_tokens": 61}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00140635, "allowance": 0.00140635, "tokens": {"input": 2591, "output": 1901, "reasoning": 61, "cache_read": 2240, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
```json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Ни одна коробка не превышает limit: вес коробки после каждой укладки не больше limit",
      "check": "test",
      "why_check": "после каждой укладки в лог пишется накопленный вес коробки; отсутствие записей с весом больше limit доказывает REQ-0001",
      "expect": [
        {"match": {"event": "APP.ITEM.PLACED", "detail.box_weight": {"gte": 0}}, "min": 1},
        {"none": {"event": "APP.ITEM.PLACED", "detail.box_weight": {"gt": 10}}},
        {"none": {"event": "APP.BOX.SEALED", "detail.weight": {"gt": 10}}}
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C2",
      "text": "Обычный товар попадает в существующую подходящую коробку, иначе открывается новая; обычный товар не отклоняется",
      "check": "test",
      "why_check": "при укладке обычного товара в лог пишется номер коробки и причина открытия новой (no_fit); обычные товары никогда не попадают в rejected",
      "expect": [
        {"match": {"event": "APP.ITEM.PLACED", "detail.fragile": false}, "min": 1},
        {"none": {"event": "APP.ITEM.REJECTED", "detail.fragile": {"ne": false}}},
        {"none": {"event": "APP.BOX.OPENED", "detail.reason": {"in": ["error", "skip_existing"]}}}
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C3",
      "text": "Хрупкий товар едет один: для него открывается новая коробка, и в коробке с хрупким товаром ровно один предмет",
      "check": "test",
      "why_check": "открытие коробки под хрупкий товар помечается reason=fragile, а при закрытии коробки пишется число предметов; коробки с хрупким товаром должны иметь ровно 1 предмет",
      "expect": [
        {"match": {"event": "APP.BOX.OPENED", "detail.reason": "fragile"}, "min": 1},
        {"none": {"event": "APP.BOX.SEALED", "detail.fragile": true, "detail.count": {"ne": 1}}}
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C4",
      "text": "Товар тяжелее limit отклоняется и никогда не укладывается, даже если хрупкий",
      "check": "test",
      "why_check": "отклонение пишется событием APP.ITEM.REJECTED с весом товара; укладка тяжёлого товара отсутствует в логе",
      "expect": [
        {"match": {"event": "APP.ITEM.REJECTED", "detail.weight": {"gt": 10}}, "min": 1},
        {"none": {"event": "APP.ITEM.PLACED", "detail.weight": {"gt": 10}}}
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C5",
      "text": "Каждый товар разрешается ровно один раз: либо уложен, либо отклонён, без третьих исходов",
      "check": "test",
      "why_check": "для каждого товара пишется итоговая запись APP.ITEM.RESOLVED с исходом placed или rejected; исходы вне этого множества запрещены",
      "expect": [
        {"match": {"event": "APP.ITEM.RESOLVED", "detail.outcome": "placed"}, "min": 1},
        {"match": {"event": "APP.ITEM.RESOLVED", "detail.outcome": "rejected"}, "min": 1},
        {"none": {"event": "APP.ITEM.RESOLVED", "detail.outcome": {"in": ["lost", "skipped", "pending"]}}},
        {"none": {"event": "APP.ITEM.RESOLVED", "detail.item": {"exists": false}}}
      ]
    }
  ]
}
```

```python
from src.log import emit


def solve(data: dict) -> dict:
    limit = data["limit"]
    boxes = []  # [вес, [ids], fragile]
    rejected = []

    for item in data["items"]:
        iid = item["id"]
        w = item["weight"]
        fragile = item.get("fragile", False)

        if w > limit:
            emit("M-APP", "APP.ITEM.REJECTED", "c-4", level="INFO",
                 req=["REQ-0004"], detail={"id": iid, "weight": w, "limit": limit, "fragile": fragile})
            emit("M-APP", "APP.ITEM.RESOLVED", "c-5", level="INFO",
                 req=["REQ-0005"], detail={"item": iid, "outcome": "rejected"})
            rejected.append(iid)
            continue

        if fragile:
            boxes.append([w, [iid], True])
            target = len(boxes) - 1
            emit("M-APP", "APP.BOX.OPENED", "c-3", level="INFO",
                 req=["REQ-0003"], detail={"box": target, "reason": "fragile", "item": iid})
            emit("M-APP", "APP.ITEM.PLACED", "c-1", level="INFO",
                 req=["REQ-0001", "REQ-0003"],
                 detail={"id": iid, "box": target, "weight": w,
                         "box_weight": w, "fragile": True})
        else:
            target = None
            for i, b in enumerate(boxes):
                if not b[2] and b[0] + w <= limit:
                    target = i
                    break
            if target is None:
                boxes.append([w, [iid], False])
                target = len(boxes) - 1
                emit("M-APP", "APP.BOX.OPENED", "c-2", level="INFO",
                     req=["REQ-0002"], detail={"box": target, "reason": "no_fit", "item": iid})
            b = boxes[target]
            b[0] += w
            b[1].append(iid)
            emit("M-APP", "APP.ITEM.PLACED", "c-1", level="INFO",
                 req=["REQ-0001", "REQ-0002"],
                 detail={"id": iid, "box": target, "weight": w,
                         "box_weight": b[0], "fragile": False})

        emit("M-APP", "APP.ITEM.RESOLVED", "c-5", level="INFO",
             req=["REQ-0005"], detail={"item": iid, "outcome": "placed"})

    for i, b in enumerate(boxes):
        emit("M-APP", "APP.BOX.SEALED", "c-1", level="INFO",
             req=["REQ-0001", "REQ-0003"],
             detail={"box": i, "weight": b[0], "count": len(b[1]), "fragile": b[2]})

    return {"boxes": [b[1] for b in boxes], "rejected": rejected}
```

```json
[
  {"limit": 10, "items": [{"id": "a", "weight": 4, "fragile": false}, {"id": "b", "weight": 6, "fragile": false}, {"id": "c", "weight": 7, "fragile": false}, {"id": "d", "weight": 5, "fragile": true}, {"id": "e", "weight": 3, "fragile": false}, {"id": "f", "weight": 12, "fragile": false}, {"id": "g", "weight": 11, "fragile": true}]},
  {"limit": 5, "items": [{"id": "x", "weight": 5, "fragile": false}, {"id": "y", "weight": 6, "fragile": true}, {"id": "z", "weight": 1, "fragile": false}]},
  {"limit": 10, "items": []}
]
```

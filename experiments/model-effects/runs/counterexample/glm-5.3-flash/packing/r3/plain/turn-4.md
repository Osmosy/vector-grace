<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 6772, "completion_tokens": 3652, "total_tokens": 10424, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 760}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0028418, "allowance": 0.0028418, "tokens": {"input": 6772, "output": 3652, "reasoning": 760, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Вес каждой коробки не превышает limit",
      "check": "test",
      "why_check": "при каждом размещении логируется суммарный вес коробки; отсутствие записей с весом больше 10 (limit во всех сценариях) доказывает соблюдение лимита",
      "expect": [
        {"match": {"event": "APP.ITEM.PLACED", "detail.box_total": {"exists": true}}, "min": 1},
        {"none": {"event": "APP.ITEM.PLACED", "detail.box_total": {"gt": 10}}}
      ]
    },
    {
      "id": "C2",
      "text": "Коробка с весом ровно limit допустима",
      "check": "test",
      "why_check": "в сценарии с limit=10 товар веса 10 размещается, а не отклоняется: лог содержит размещение с суммарным весом ровно 10",
      "expect": [
        {"match": {"event": "APP.ITEM.PLACED", "detail.box_total": {"eq": 10}, "detail.id": "exact"}, "min": 1}
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "Обычный товар кладётся в первую подходящую существующую коробку",
      "check": "test",
      "why_check": "товар c (вес 2) помещается в коробку 0 (4+4+2=10), поэтому событие открытия новой коробки для него отсутствует",
      "expect": [
        {"match": {"event": "APP.ITEM.PLACED", "detail.fragile": false, "detail.box_index": {"gte": 0}}, "min": 1},
        {"none": {"event": "APP.BOX.OPEN", "detail.reason": "no_fit", "detail.for_item": "c"}}
      ]
    },
    {
      "id": "C4",
      "text": "Если обычный товар никуда не помещается, открывается новая коробка",
      "check": "test",
      "why_check": "в сценарии x1,x2,x3 при limit=10 товар x2 не помещается в коробку 0, открывается коробка 1, и x2 кладётся именно в неё",
      "expect": [
        {"match": {"event": "APP.BOX.OPEN", "detail.reason": "no_fit", "detail.for_item": "x2", "detail.box_index": 1}, "min": 1},
        {"match": {"event": "APP.ITEM.PLACED", "detail.id": "x2", "detail.box_index": 1}, "min": 1}
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C5",
      "text": "Хрупкий товар едет в отдельной новой коробке",
      "check": "test",
      "why_check": "лог содержит открытие коробки с причиной fragile и размещение хрупкого товара в неё",
      "expect": [
        {"match": {"event": "APP.BOX.OPEN", "detail.reason": "fragile"}, "min": 1},
        {"match": {"event": "APP.ITEM.PLACED", "detail.fragile": true}, "min": 1}
      ]
    },
    {
      "id": "C6",
      "text": "В коробку с хрупким товаром больше ничего не кладут",
      "check": "test",
      "why_check": "в сценарии p1..p5,frag хрупкий товар попадает в коробку 5, и ни один обычный товар ни в одном сценарии не размещается в коробке 5; коробка с хрупким товаром закрывается сразу",
      "expect": [
        {"match": {"event": "APP.BOX.OPEN", "detail.reason": "fragile", "detail.for_item": "frag", "detail.box_index": 5}, "min": 1},
        {"match": {"event": "APP.BOX.CLOSED", "detail.reason": "fragile", "detail.box_index": 5}, "min": 1},
        {"none": {"event": "APP.ITEM.PLACED", "detail.box_index": 5, "detail.fragile": false}}
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C7",
      "text": "Товар тяжелее limit попадает в rejected",
      "check": "test",
      "why_check": "лог содержит событие отклонения с причиной over_limit и без последующего размещения",
      "expect": [
        {"match": {"event": "APP.ITEM.REJECTED", "detail.reason": "over_limit"}, "min": 1},
        {"none": {"event": "APP.ITEM.PLACED", "detail.id": "heavy"}}
      ]
    },
    {
      "id": "C8",
      "text": "Хрупкий товар тяжелее limit тоже отклоняется, а не укладывается",
      "check": "test",
      "why_check": "для перегруженного хрупкого товара нет события открытия коробки с причиной fragile",
      "expect": [
        {"match": {"event": "APP.ITEM.REJECTED", "detail.reason": "over_limit", "detail.fragile": true}, "min": 1},
        {"none": {"event": "APP.BOX.OPEN", "detail.reason": "fragile", "detail.for_item": "hfrag"}}
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C9",
      "text": "Каждый товар либо размещён, либо отклонён, ровно один раз",
      "check": "test",
      "why_check": "в сценарии из 5 товаров в сводке placed_plus_rejected равно items_count (5), дубликатов нет",
      "expect": [
        {"match": {"event": "APP.SUMMARY", "detail.placed_plus_rejected": {"eq": 5}, "detail.items_count": {"eq": 5}, "detail.duplicate_ids": 0}, "min": 1}
      ]
    },
    {
      "id": "C10",
      "text": "Отклонённый товар не появляется ни в одной коробке",
      "check": "test",
      "why_check": "итоговая сводка фиксирует, что множества размещённых и отклонённых id не пересекаются",
      "expect": [
        {"match": {"event": "APP.SUMMARY", "detail.intersection_placed_rejected": 0}, "min": 1}
      ]
    }
  ]
}
>>>

<<<FILE src/app.py
from src.log import emit


def solve(data: dict) -> dict:
    limit = data["limit"]
    boxes = []          # список списков id
    weights = []        # вес каждой коробки
    closed = set()      # индексы закрытых коробок
    rejected = []
    placed = []
    placed_ids = set()
    rejected_ids = set()

    for item in data["items"]:
        iid = item["id"]
        w = item["weight"]
        fragile = item.get("fragile", False)

        if w > limit:
            rejected.append(iid)
            rejected_ids.add(iid)
            emit("M-APP", "APP.ITEM.REJECTED", "c-7", level="INFO",
                 req=["REQ-0004"], detail={"id": iid, "weight": w,
                                           "reason": "over_limit", "fragile": fragile})
            continue

        if fragile:
            boxes.append([iid])
            weights.append(w)
            idx = len(boxes) - 1
            closed.add(idx)
            placed.append(iid)
            placed_ids.add(iid)
            emit("M-APP", "APP.BOX.OPEN", "c-5", level="INFO",
                 req=["REQ-0003"], detail={"reason": "fragile", "for_item": iid,
                                           "box_index": idx})
            emit("M-APP", "APP.ITEM.PLACED", "c-5", level="INFO",
                 req=["REQ-0003"], detail={"id": iid, "fragile": True,
                                           "box_index": idx, "box_total": w})
            emit("M-APP", "APP.BOX.CLOSED", "c-6", level="INFO",
                 req=["REQ-0003"], detail={"box_index": idx, "reason": "fragile",
                                           "for_item": iid})
            continue

        target = None
        for i, bw in enumerate(weights):
            if i not in closed and bw + w <= limit:
                target = i
                break

        if target is not None:
            boxes[target].append(iid)
            weights[target] += w
            placed.append(iid)
            placed_ids.add(iid)
            emit("M-APP", "APP.ITEM.PLACED", "c-3", level="INFO",
                 req=["REQ-0001", "REQ-0002"],
                 detail={"id": iid, "fragile": False, "box_index": target,
                         "box_total": weights[target]})
        else:
            boxes.append([iid])
            weights.append(w)
            idx = len(boxes) - 1
            placed.append(iid)
            placed_ids.add(iid)
            emit("M-APP", "APP.BOX.OPEN", "c-4", level="INFO",
                 req=["REQ-0002"], detail={"reason": "no_fit", "for_item": iid,
                                           "box_index": idx})
            emit("M-APP", "APP.ITEM.PLACED", "c-4", level="INFO",
                 req=["REQ-0001", "REQ-0002"],
                 detail={"id": iid, "fragile": False, "box_index": idx,
                         "box_total": w})

    all_ids = [it["id"] for it in data["items"]]
    duplicates = len(all_ids) - len(set(all_ids))
    intersection = len(placed_ids & rejected_ids)
    emit("M-APP", "APP.SUMMARY", "c-9", level="INFO",
         req=["REQ-0005"],
         detail={"placed": len(placed), "rejected": len(rejected),
                 "placed_plus_rejected": len(placed) + len(rejected),
                 "items_count": len(all_ids),
                 "duplicate_ids": duplicates,
                 "intersection_placed_rejected": intersection})

    return {"boxes": boxes, "rejected": rejected}
>>>

<<<FILE scenario.json
[
  {"limit": 10, "items": [
    {"id": "a", "weight": 4, "fragile": false},
    {"id": "b", "weight": 4, "fragile": false},
    {"id": "c", "weight": 2, "fragile": false}
  ]},

  {"limit": 10, "items": [
    {"id": "exact", "weight": 10, "fragile": false}
  ]},

  {"limit": 10, "items": [
    {"id": "x1", "weight": 6, "fragile": false},
    {"id": "x2", "weight": 6, "fragile": false},
    {"id": "x3", "weight": 3, "fragile": false}
  ]},

  {"limit": 10, "items": [
    {"id": "f1", "weight": 3, "fragile": true},
    {"id": "o1", "weight": 5, "fragile": false}
  ]},

  {"limit": 10, "items": [
    {"id": "heavy", "weight": 11, "fragile": false}
  ]},

  {"limit": 10, "items": [
    {"id": "hfrag", "weight": 12, "fragile": true},
    {"id": "ok", "weight": 5, "fragile": false}
  ]},

  {"limit": 10, "items": [
    {"id": "m1", "weight": 5, "fragile": false},
    {"id": "m2", "weight": 7, "fragile": false},
    {"id": "m3", "weight": 4, "fragile": false},
    {"id": "m4", "weight": 10, "fragile": false},
    {"id": "m5", "weight": 15, "fragile": true}
  ]},

  {"limit": 10, "items": [
    {"id": "p1", "weight": 6, "fragile": false},
    {"id": "p2", "weight": 6, "fragile": false},
    {"id": "p3", "weight": 6, "fragile": false},
    {"id": "p4", "weight": 6, "fragile": false},
    {"id": "p5", "weight": 6, "fragile": false},
    {"id": "frag", "weight": 3, "fragile": true}
  ]}
]
>>>

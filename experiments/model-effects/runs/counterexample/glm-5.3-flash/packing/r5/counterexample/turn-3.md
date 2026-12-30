<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 5587, "completion_tokens": 3727, "total_tokens": 9314, "prompt_tokens_details": {"cached_tokens": 3360}, "completion_tokens_details": {"reasoning_tokens": 38}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00229835, "allowance": 0.00229835, "tokens": {"input": 2227, "output": 3727, "reasoning": 38, "cache_read": 3360, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Суммарный вес каждой коробки не превышает limit",
      "check": "test",
      "why_check": "при укладке логируется вес коробки после добавления; условие проверяет, что ни одна запись о весе не превышает limit",
      "expect": [
        {"match": {"event": "APP.BOX.WEIGHT"}, "min": 1},
        {"none": {"event": "APP.BOX.WEIGHT", "detail.weight": {"gt": 10}}}
      ],
      "counterexample": {
        "text": "в коробку положили больше, чем limit: вес стал 14 при limit 10",
        "log": [
          {"event": "APP.BOX.OPEN", "detail": {"box": 1}},
          {"event": "APP.ITEM.PLACED", "detail": {"item": "a", "box": 1}},
          {"event": "APP.BOX.WEIGHT", "detail": {"box": 1, "weight": 14, "limit": 10}}
        ]
      }
    },
    {
      "id": "C2",
      "text": "Коробка с весом ровно limit допустима (граничный случай не отклоняется)",
      "check": "test",
      "why_check": "тест укладывает товары суммарно ровно limit; лог показывает размещение без rejected",
      "expect": [
        {"match": {"event": "APP.BOX.WEIGHT", "detail.weight": 10}, "min": 1},
        {"none": {"event": "APP.ITEM.REJECTED", "detail.reason": "OVER_LIMIT"}}
      ],
      "counterexample": {
        "text": "проверка использует строгое неравенство, и товар весом ровно limit отклонён",
        "log": [
          {"event": "APP.BOX.OPEN", "detail": {"box": 1}},
          {"event": "APP.ITEM.REJECTED", "detail": {"item": "a", "reason": "OVER_LIMIT"}},
          {"event": "APP.BOX.WEIGHT", "detail": {"box": 1, "weight": 4, "limit": 10}}
        ]
      }
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "Обычный товар кладётся в первую существующую коробку, куда помещается, иначе открывается новая",
      "check": "test",
      "why_check": "тест с двумя коробками проверяет, что товар выбирает первую подходящую коробку по номеру, а не более позднюю",
      "expect": [
        {"match": {"event": "APP.ITEM.PLACED", "detail.item": "b", "detail.box": {"gte": 1}}, "min": 1},
        {"none": {"event": "APP.ITEM.PLACED", "detail.item": "b", "detail.box": {"gt": 2}}},
        {"none": {"event": "APP.BOX.OPEN", "detail.reason": "SKIP_FITTING"}}
      ],
      "counterexample": {
        "text": "обычный товар положили во вторую коробку, хотя он помещался в первую",
        "log": [
          {"event": "APP.BOX.OPEN", "detail": {"box": 1}},
          {"event": "APP.ITEM.PLACED", "detail": {"item": "a", "box": 1}},
          {"event": "APP.BOX.OPEN", "detail": {"box": 2}},
          {"event": "APP.ITEM.PLACED", "detail": {"item": "b", "box": 2}},
          {"event": "APP.BOX.WEIGHT", "detail": {"box": 1, "weight": 4, "limit": 10}},
          {"event": "APP.BOX.WEIGHT", "detail": {"box": 2, "weight": 4, "limit": 10}}
        ]
      }
    },
    {
      "id": "C4",
      "text": "Если обычный товар никуда не помещается, открывается новая коробка с причиной NO_FIT",
      "check": "test",
      "why_check": "лог содержит событие открытия коробки с причиной NO_FIT и укладку товара, не помещающегося в существующие коробки",
      "expect": [
        {"match": {"event": "APP.BOX.OPEN", "detail.reason": "NO_FIT"}, "min": 1},
        {"match": {"event": "APP.ITEM.PLACED", "detail.item": "c"}, "min": 1}
      ],
      "counterexample": {
        "text": "товар, не помещающийся ни в одну коробку, отклонён вместо открытия новой коробки",
        "log": [
          {"event": "APP.BOX.OPEN", "detail": {"box": 1}},
          {"event": "APP.ITEM.PLACED", "detail": {"item": "a", "box": 1}},
          {"event": "APP.BOX.WEIGHT", "detail": {"box": 1, "weight": 9, "limit": 10}},
          {"event": "APP.ITEM.REJECTED", "detail": {"item": "c", "reason": "OVER_LIMIT"}}
        ]
      }
    }
  ],
  "REQ-0003": [
    {
      "id": "C5",
      "text": "Хрупкий товар открывает новую коробку и едет один",
      "check": "test",
      "why_check": "лог фиксирует открытие коробки с причиной FRAGILE и укладку хрупкого товара в неё; проверяется, что после хрупкого товара в коробку с FRAGILE-открытием ничего не добавлено",
      "expect": [
        {"match": {"event": "APP.BOX.OPEN", "detail.reason": "FRAGILE"}, "min": 1},
        {"match": {"event": "APP.ITEM.PLACED", "detail.fragile": true}, "min": 1},
        {"none": {"event": "APP.ITEM.PLACED", "detail.box": 2, "detail.fragile": false}}
      ],
      "counterexample": {
        "text": "в коробку с хрупким товаром положили ещё обычный товар",
        "log": [
          {"event": "APP.BOX.OPEN", "detail": {"box": 1}},
          {"event": "APP.ITEM.PLACED", "detail": {"item": "a", "box": 1, "fragile": false}},
          {"event": "APP.BOX.OPEN", "detail": {"box": 2, "reason": "FRAGILE"}},
          {"event": "APP.ITEM.PLACED", "detail": {"item": "f", "box": 2, "fragile": true}},
          {"event": "APP.ITEM.PLACED", "detail": {"item": "b", "box": 2, "fragile": false}},
          {"event": "APP.BOX.WEIGHT", "detail": {"box": 2, "weight": 9, "limit": 10}}
        ]
      }
    }
  ],
  "REQ-0004": [
    {
      "id": "C6",
      "text": "Товар тяжелее limit попадает в rejected с причиной OVER_LIMIT",
      "check": "test",
      "why_check": "тест подаёт товар тяжелее limit; лог содержит событие отклонения с причиной OVER_LIMIT и не содержит его укладки",
      "expect": [
        {"match": {"event": "APP.ITEM.REJECTED", "detail.item": "heavy", "detail.reason": "OVER_LIMIT"}, "min": 1},
        {"none": {"event": "APP.ITEM.PLACED", "detail.item": "heavy"}}
      ],
      "counterexample": {
        "text": "перегруженный товар уложен в коробку вместо отклонения",
        "log": [
          {"event": "APP.BOX.OPEN", "detail": {"box": 1, "reason": "NO_FIT"}},
          {"event": "APP.ITEM.PLACED", "detail": {"item": "heavy", "box": 1}},
          {"event": "APP.BOX.WEIGHT", "detail": {"box": 1, "weight": 12, "limit": 10}}
        ]
      }
    },
    {
      "id": "C7",
      "text": "Хрупкий тяжелее limit тоже отклоняется (fragile не отменяет проверку веса)",
      "check": "test",
      "why_check": "тест подаёт хрупкий товар тяжелее limit; лог показывает отклонение и отсутствие открытия отдельной FRAGILE-коробки для него",
      "expect": [
        {"match": {"event": "APP.ITEM.REJECTED", "detail.item": "heavyf", "detail.reason": "OVER_LIMIT"}, "min": 1},
        {"none": {"event": "APP.BOX.OPEN", "detail.reason": "FRAGILE", "detail.for_item": "heavyf"}}
      ],
      "counterexample": {
        "text": "хрупкий перегруз открыл отдельную коробку и был уложен, несмотря на вес",
        "log": [
          {"event": "APP.BOX.OPEN", "detail": {"box": 1, "reason": "FRAGILE", "for_item": "heavyf"}},
          {"event": "APP.ITEM.PLACED", "detail": {"item": "heavyf", "box": 1, "fragile": true}},
          {"event": "APP.BOX.WEIGHT", "detail": {"box": 1, "weight": 12, "limit": 10}}
        ]
      }
    }
  ],
  "REQ-0005": [
    {
      "id": "C8",
      "text": "Каждый товар фигурирует в логе ровно один раз: либо PLACED, либо REJECTED",
      "check": "test",
      "why_check": "тест прогоняет набор товаров и проверяет, что для каждого id есть ровно одно событие PLACED или REJECTED",
      "expect": [
        {"match": {"event": "APP.ITEM.PLACED", "detail.item": {"in": ["a", "b", "f"]}}, "min": 3},
        {"match": {"event": "APP.ITEM.REJECTED", "detail.item": "heavy"}, "min": 1},
        {"none": {"event": "APP.ITEM.PLACED", "detail.item": "heavy"}},
        {"none": {"event": "APP.ITEM.REJECTED", "detail.item": {"in": ["a", "b", "f"]}}}
      ],
      "counterexample": {
        "text": "товар b уложен дважды (оказался в двух коробках)",
        "log": [
          {"event": "APP.BOX.OPEN", "detail": {"box": 1}},
          {"event": "APP.ITEM.PLACED", "detail": {"item": "a", "box": 1}},
          {"event": "APP.ITEM.PLACED", "detail": {"item": "b", "box": 1}},
          {"event": "APP.BOX.OPEN", "detail": {"box": 2}},
          {"event": "APP.ITEM.PLACED", "detail": {"item": "b", "box": 2}},
          {"event": "APP.BOX.WEIGHT", "detail": {"box": 1, "weight": 8, "limit": 10}},
          {"event": "APP.BOX.WEIGHT", "detail": {"box": 2, "weight": 4, "limit": 10}}
        ]
      }
    }
  ]
}
>>>

<<<FILE src/app.py
def solve(data: dict) -> dict:
    from src.log import emit

    limit = data["limit"]
    boxes = []          # [вес, [id...], closed]
    rejected = []

    for item in data["items"]:
        iid = item["id"]
        w = item["weight"]
        fragile = item.get("fragile", False)

        if w > limit:
            emit("M-APP", "APP.ITEM.REJECTED", "c-6", level="INFO",
                 req=["REQ-0004", "REQ-0005"],
                 detail={"item": iid, "reason": "OVER_LIMIT", "weight": w, "limit": limit})
            rejected.append(iid)
            continue

        if fragile:
            box_no = len(boxes) + 1
            boxes.append([w, [iid], True])
            emit("M-APP", "APP.BOX.OPEN", "c-5", level="INFO",
                 req=["REQ-0003"],
                 detail={"box": box_no, "reason": "FRAGILE", "for_item": iid})
            emit("M-APP", "APP.ITEM.PLACED", "c-5", level="INFO",
                 req=["REQ-0003", "REQ-0005"],
                 detail={"item": iid, "box": box_no, "fragile": True})
            emit("M-APP", "APP.BOX.WEIGHT", "c-1", level="INFO",
                 req=["REQ-0001"],
                 detail={"box": box_no, "weight": w, "limit": limit})
            continue

        target = None
        for i, b in enumerate(boxes):
            if b[2]:
                continue
            if b[0] + w <= limit:
                target = i
                break

        if target is None:
            box_no = len(boxes) + 1
            boxes.append([w, [iid], False])
            emit("M-APP", "APP.BOX.OPEN", "c-4", level="INFO",
                 req=["REQ-0002"],
                 detail={"box": box_no, "reason": "NO_FIT"})
        else:
            box_no = target + 1

        idx = target if target is not None else len(boxes) - 1
        boxes[idx][0] += w
        boxes[idx][1].append(iid)
        emit("M-APP", "APP.ITEM.PLACED", "c-3", level="INFO",
             req=["REQ-0002", "REQ-0005"],
             detail={"item": iid, "box": box_no, "fragile": False})
        emit("M-APP", "APP.BOX.WEIGHT", "c-1", level="INFO",
             req=["REQ-0001"],
             detail={"box": box_no, "weight": boxes[idx][0], "limit": limit})

    return {
        "boxes": [b[1] for b in boxes],
        "rejected": rejected,
    }
>>>

<<<FILE scenario.json
[
  {"limit": 10, "items": [{"id": "a", "weight": 4, "fragile": false}, {"id": "b", "weight": 4, "fragile": false}, {"id": "c", "weight": 5, "fragile": false}]},
  {"limit": 10, "items": [{"id": "a", "weight": 9, "fragile": false}, {"id": "c", "weight": 4, "fragile": false}]},
  {"limit": 10, "items": [{"id": "a", "weight": 4, "fragile": false}, {"id": "f", "weight": 5, "fragile": true}, {"id": "b", "weight": 4, "fragile": false}]},
  {"limit": 10, "items": [{"id": "a", "weight": 4, "fragile": false}, {"id": "heavy", "weight": 12, "fragile": false}]},
  {"limit": 10, "items": [{"id": "a", "weight": 4, "fragile": false}, {"id": "heavyf", "weight": 12, "fragile": true}]},
  {"limit": 10, "items": [{"id": "a", "weight": 4, "fragile": false}, {"id": "b", "weight": 4, "fragile": false}, {"id": "f", "weight": 5, "fragile": true}, {"id": "heavy", "weight": 12, "fragile": false}]},
  {"limit": 10, "items": [{"id": "x", "weight": 10, "fragile": false}, {"id": "y", "weight": 10, "fragile": false}]},
  {"limit": 10, "items": [{"id": "f", "weight": 10, "fragile": true}, {"id": "b", "weight": 3, "fragile": false}]}
]
>>>

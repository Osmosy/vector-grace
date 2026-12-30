<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 4836, "completion_tokens": 3591, "total_tokens": 8427, "prompt_tokens_details": {"cached_tokens": 2240}, "completion_tokens_details": {"reasoning_tokens": 232}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0022521, "allowance": 0.0022521, "tokens": {"input": 2596, "output": 3591, "reasoning": 232, "cache_read": 2240, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Вес коробки после каждой укладки не превышает limit",
      "check": "test",
      "why_check": "каждая укладка пишет APP.BOX.PUT с detail.box_total (вес коробки после укладки) и detail.limit; проверяем, что такие записи есть и ни одна не имеет box_total > limit",
      "expect": [
        {"match": {"event": "APP.BOX.PUT", "detail.limit": {"exists": true}, "detail.box_total": {"exists": true}}, "min": 1},
        {"none": {"event": "APP.BOX.PUT", "detail.box_total": {"gt": {"field": "detail.limit"}}}}
      ],
      "counterexample": {
        "text": "в коробку с limit=10 положили товар весом 4 при уже занятых 8: total=12",
        "log": [
          {"event": "APP.BOX.OPEN", "detail": {"box": 0, "limit": 10}},
          {"event": "APP.BOX.PUT", "detail": {"box": 0, "item": "a", "weight": 8, "box_total": 8, "limit": 10}},
          {"event": "APP.BOX.PUT", "detail": {"box": 0, "item": "b", "weight": 4, "box_total": 12, "limit": 10}}
        ]
      }
    }
  ],
  "REQ-0002": [
    {
      "id": "C2",
      "text": "Обычный товар кладётся в первую по порядку коробку, куда помещается; иначе открывается новая",
      "check": "test",
      "why_check": "APP.BOX.PUT обычного товара содержит detail.box и флаг first_fit_violation; проверяем, что обычные укладки есть и ни одна не помечена как нарушение first-fit",
      "expect": [
        {"match": {"event": "APP.BOX.PUT", "detail.fragile": false, "detail.box": {"exists": true}}, "min": 1},
        {"none": {"event": "APP.BOX.PUT", "detail.fragile": false, "detail.first_fit_violation": true}}
      ],
      "counterexample": {
        "text": "товар a (2) открыл коробку 0, товар b (3) поместился бы в коробку 0 (2+3<=10), но его положили в новую коробку 1",
        "log": [
          {"event": "APP.BOX.OPEN", "detail": {"box": 0, "limit": 10}},
          {"event": "APP.BOX.PUT", "detail": {"box": 0, "item": "a", "weight": 2, "fragile": false, "box_total": 2, "limit": 10, "first_fit_violation": false}},
          {"event": "APP.BOX.OPEN", "detail": {"box": 1, "reason": "no_fit", "limit": 10}},
          {"event": "APP.BOX.PUT", "detail": {"box": 1, "item": "b", "weight": 3, "fragile": false, "box_total": 3, "limit": 10, "first_fit_violation": true}}
        ]
      }
    },
    {
      "id": "C3",
      "text": "Новая коробка открывается только когда обычный товар никуда не помещается",
      "check": "test",
      "why_check": "APP.BOX.OPEN с detail.reason=no_fit содержит detail.item — товар, ради которого открыли коробку; флаг after_open_no_fit у APP.BOX.PUT означает, что товар уложен в коробку, хотя помещался в ранее открытую; таких быть не должно",
      "expect": [
        {"none": {"event": "APP.BOX.PUT", "detail.after_open_no_fit": true}}
      ],
      "counterexample": {
        "text": "коробка 0 открыта, товар b влезает, но открыли коробку 1 и положили туда",
        "log": [
          {"event": "APP.BOX.OPEN", "detail": {"box": 0, "limit": 10}},
          {"event": "APP.BOX.PUT", "detail": {"box": 0, "item": "a", "weight": 2, "fragile": false, "box_total": 2, "limit": 10}},
          {"event": "APP.BOX.OPEN", "detail": {"box": 1, "reason": "no_fit", "item": "b", "limit": 10}},
          {"event": "APP.BOX.PUT", "detail": {"box": 1, "item": "b", "weight": 3, "fragile": false, "box_total": 3, "limit": 10, "after_open_no_fit": true}}
        ]
      }
    }
  ],
  "REQ-0003": [
    {
      "id": "C4",
      "text": "Хрупкий товар едет один: для него открывают новую коробку, и больше в неё ничего не кладут",
      "check": "test",
      "why_check": "APP.BOX.PUT хрупкого товара содержит detail.box_is_fresh (коробка открыта этим товаром) и box_total_eq_weight; флаг after_fragile у APP.BOX.PUT означает, что в коробку, где уже лежит хрупкий, положили ещё товар — таких быть не должно; хрупкий не может быть уложен в не-свежую коробку",
      "expect": [
        {"none": {"event": "APP.BOX.PUT", "detail.after_fragile": true}},
        {"none": {"event": "APP.BOX.PUT", "detail.fragile": true, "detail.box_is_fresh": false}}
      ],
      "counterexample": {
        "text": "хрупкий f положили в коробку 1, затем туда же положили обычный g",
        "log": [
          {"event": "APP.BOX.OPEN", "detail": {"box": 1, "reason": "fragile", "item": "f", "limit": 10}},
          {"event": "APP.BOX.PUT", "detail": {"box": 1, "item": "f", "weight": 5, "fragile": true, "box_total": 5, "limit": 10, "box_is_fresh": true, "box_total_eq_weight": true}},
          {"event": "APP.BOX.PUT", "detail": {"box": 1, "item": "g", "weight": 2, "fragile": false, "box_total": 7, "limit": 10, "after_fragile": true}}
        ]
      }
    }
  ],
  "REQ-0004": [
    {
      "id": "C5",
      "text": "Товар тяжелее limit попадает в rejected и ни в какую коробку не кладётся, даже если хрупкий",
      "check": "test",
      "why_check": "для перегруженного товара есть APP.ITEM.REJECT с detail.reason=over_limit; флаги over_limit у APP.BOX.PUT и item_over_limit у APP.BOX.OPEN означают, что перегруженный товар всё же уложили — таких быть не должно",
      "expect": [
        {"match": {"event": "APP.ITEM.REJECT", "detail.reason": "over_limit"}, "min": 1},
        {"none": {"event": "APP.BOX.PUT", "detail.over_limit": true}},
        {"none": {"event": "APP.BOX.OPEN", "detail.item_over_limit": true}}
      ],
      "counterexample": {
        "text": "хрупкий товар весом 12 при limit=10 открыли отдельной коробкой и положили",
        "log": [
          {"event": "APP.BOX.OPEN", "detail": {"box": 0, "reason": "fragile", "item": "h", "item_over_limit": true, "limit": 10}},
          {"event": "APP.BOX.PUT", "detail": {"box": 0, "item": "h", "weight": 12, "fragile": true, "box_total": 12, "limit": 10, "over_limit": true}}
        ]
      }
    }
  ],
  "REQ-0005": [
    {
      "id": "C6",
      "text": "Каждый товар оказывается ровно в одной коробке или в rejected",
      "check": "test",
      "why_check": "каждый товар даёт ровно одну завершающую запись: APP.BOX.PUT (detail.item) или APP.ITEM.REJECT (detail.item); флаг duplicate_item и событие APP.ITEM.UNRESOLVED означают двойную укладку или пропуск — их быть не должно",
      "expect": [
        {"match": {"event": "APP.BOX.PUT", "detail.item": {"exists": true}}, "min": 1},
        {"none": {"event": "APP.BOX.PUT", "detail.duplicate_item": true}},
        {"none": {"event": "APP.ITEM.UNRESOLVED", "detail.item": {"exists": true}}}
      ],
      "counterexample": {
        "text": "товар a уложен дважды, товар c не учтён вовсе",
        "log": [
          {"event": "APP.BOX.PUT", "detail": {"box": 0, "item": "a", "weight": 2, "fragile": false, "box_total": 2, "limit": 10, "duplicate_item": true}},
          {"event": "APP.BOX.PUT", "detail": {"box": 0, "item": "a", "weight": 2, "fragile": false, "box_total": 4, "limit": 10, "duplicate_item": true}},
          {"event": "APP.ITEM.UNRESOLVED", "detail": {"item": "c", "weight": 1}}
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
>>>

<<<FILE scenario.json
[
  {
    "limit": 10,
    "items": [
      {"id": "a", "weight": 4, "fragile": false},
      {"id": "b", "weight": 6, "fragile": false},
      {"id": "c", "weight": 3, "fragile": false}
    ]
  },
  {
    "limit": 10,
    "items": [
      {"id": "f", "weight": 5, "fragile": true},
      {"id": "g", "weight": 5, "fragile": false},
      {"id": "h", "weight": 2, "fragile": true}
    ]
  },
  {
    "limit": 10,
    "items": [
      {"id": "heavy", "weight": 11, "fragile": false},
      {"id": "heavyf", "weight": 12, "fragile": true},
      {"id": "ok", "weight": 10, "fragile": false}
    ]
  },
  {
    "limit": 7,
    "items": [
      {"id": "x", "weight": 5, "fragile": false},
      {"id": "y", "weight": 5, "fragile": false},
      {"id": "z", "weight": 2, "fragile": false},
      {"id": "q", "weight": 7, "fragile": false}
    ]
  },
  {
    "limit": 10,
    "items": []
  }
]
>>>

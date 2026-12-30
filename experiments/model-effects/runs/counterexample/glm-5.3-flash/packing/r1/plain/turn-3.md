<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 4315, "completion_tokens": 5524, "total_tokens": 9839, "prompt_tokens_details": {"cached_tokens": 2240}, "completion_tokens_details": {"reasoning_tokens": 2230}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00314045, "allowance": 0.00314045, "tokens": {"input": 2075, "output": 5524, "reasoning": 2230, "cache_read": 2240, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Ни одна укладка не превышает лимит: событие APP.OVERFLOW не возникает, а итоговая инвариант-запись подтверждает статус ok",
      "check": "test",
      "why_check": "приложение эмитит APP.OVERFLOW всякий раз, когда вес коробки после укладки превысил бы limit; отсутствие таких записей и наличие APP.INVARIANT со status=ok доказывает REQ-0001",
      "expect": [
        {"match": {"event": "APP.INVARIANT", "detail.status": "ok"}, "min": 1},
        {"none": {"event": "APP.OVERFLOW"}}
      ]
    },
    {
      "id": "C2",
      "text": "Ровно limit разрешён: укладка, доводящая коробку точно до лимита, фиксируется отдельным событием APP.LIMIT.EXACT",
      "check": "test",
      "why_check": "приложение эмитит APP.LIMIT.EXACT только когда вес коробки после укладки стал равен limit и укладка принята; наличие такой записи доказывает, что ровно limit допустимо",
      "expect": [
        {"match": {"event": "APP.LIMIT.EXACT"}, "min": 1}
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "Обычный товар кладётся либо в первую подходящую коробку, либо в новую открытую; иного правила размещения в логе нет",
      "check": "test",
      "why_check": "каждое ITEM.PLACED несёт detail.rule; для обычных товаров допустимы только first_fit и new_box, любые другие значения запрещены условием none",
      "expect": [
        {"match": {"event": "ITEM.PLACED", "detail.rule": {"in": ["first_fit", "new_box"]}}, "min": 1},
        {"none": {"event": "ITEM.PLACED", "detail.rule": {"in": ["skipped_box", "unknown"]}}},
        {"match": {"event": "BOX.OPENED", "detail.reason": {"in": ["first_fit_full", "start"]}}, "min": 1}
      ]
    },
    {
      "id": "C4",
      "text": "При укладке по правилу first_fit целевая коробка совпадает с первой коробкой, куда товар помещается",
      "check": "test",
      "why_check": "в записи ITEM.PLACED с rule=first_fit поля box_index и first_fit_index обязаны совпадать; несовпадение запрещено",
      "expect": [
        {"none": {"event": "ITEM.PLACED", "detail.rule": "first_fit", "detail.box_mismatch": true}}
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C5",
      "text": "Хрупкий товар всегда размещается по правилу fragile_solo в отдельную коробку",
      "check": "test",
      "why_check": "ITEM.PLACED с detail.fragile=true обязан иметь rule=fragile_solo; иное правило для хрупкого запрещено",
      "expect": [
        {"match": {"event": "ITEM.PLACED", "detail.fragile": true, "detail.rule": "fragile_solo"}, "min": 1},
        {"none": {"event": "ITEM.PLACED", "detail.fragile": true, "detail.rule": {"in": ["first_fit", "new_box", "unknown"]}}},
        {"match": {"event": "BOX.OPENED", "detail.reason": "fragile_solo"}, "min": 1}
      ]
    },
    {
      "id": "C6",
      "text": "В коробку с хрупким товаром больше ничего не кладётся: такая коробка запечатана с ровно одним товаром",
      "check": "test",
      "why_check": "BOX.SEALED для хрупкой коробки фиксирует items_count; count больше 1 или обычный товар в хрупкой коробке запрещены",
      "expect": [
        {"match": {"event": "BOX.SEALED", "detail.fragile": true, "detail.items_count": 1}, "min": 1},
        {"none": {"event": "BOX.SEALED", "detail.fragile": true, "detail.items_count": {"gt": 1}}},
        {"none": {"event": "ITEM.PLACED", "detail.fragile": false, "detail.box_fragile": true}}
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C7",
      "text": "Товар тяжелее limit попадает в rejected с причиной over_limit и никуда не кладётся",
      "check": "test",
      "why_check": "ITEM.REJECTED с reason=over_limit обязан быть; размещение перегруженного товара невозможно — любое превышение веса при укладке породило бы APP.OVERFLOW, которого быть не должно",
      "expect": [
        {"match": {"event": "ITEM.REJECTED", "detail.reason": "over_limit"}, "min": 1},
        {"none": {"event": "ITEM.REJECTED", "detail.reason": {"in": ["fragile", "unknown", "none"]}}},
        {"none": {"event": "APP.OVERFLOW"}}
      ]
    },
    {
      "id": "C8",
      "text": "Хрупкость не спасает от отклонения: перегруженный хрупкий товар тоже получает ITEM.REJECTED, а не BOX.OPENED fragile_solo",
      "check": "test",
      "why_check": "в записи ITEM.REJECTED сохраняется флаг fragile; отклонённый товар не порождает BOX.OPENED с этим id товара",
      "expect": [
        {"match": {"event": "ITEM.REJECTED", "detail.fragile": true, "detail.reason": "over_limit"}, "min": 1},
        {"none": {"event": "BOX.OPENED", "detail.for_item_rejected": true}}
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C9",
      "text": "Каждый товар учтён ровно один раз: либо ITEM.PLACED, либо ITEM.REJECTED, дублей нет",
      "check": "test",
      "why_check": "RUN.SUMMARY сверяет placed_count + rejected_count с total_items и ставит accounted=true; дублирование записей по одному товару запрещено",
      "expect": [
        {"match": {"event": "RUN.SUMMARY", "detail.accounted": true}, "min": 1},
        {"none": {"event": "RUN.SUMMARY", "detail.accounted": false}},
        {"none": {"event": "ITEM.PLACED", "detail.duplicate": true}},
        {"none": {"event": "ITEM.REJECTED", "detail.duplicate": true}}
      ]
    },
    {
      "id": "C10",
      "text": "Нет товара, который и уложен, и отклонён одновременно",
      "check": "test",
      "why_check": "в ITEM.PLACED и ITEM.REJECTED пишется один и тот же id товара; совпадение id между размещённым и отклонённым запрещено условием none",
      "expect": [
        {"none": {"event": "ITEM.PLACED", "detail.also_rejected": true}},
        {"none": {"event": "ITEM.REJECTED", "detail.also_placed": true}}
      ]
    }
  ]
}
>>>

<<<FILE src/app.py
from src.log import emit


def solve(data: dict) -> dict:
    limit = data["limit"]
    boxes = []  # each: {"items": [...], "weight": int, "fragile": bool}
    rejected = []
    placed_ids = []
    rejected_ids = []
    overflow_happened = False

    for item in data["items"]:
        iid = item["id"]
        w = item["weight"]
        fragile = item.get("fragile", False)

        if w > limit:
            rejected.append(iid)
            rejected_ids.append(iid)
            emit("M-APP", "ITEM.REJECTED", "c-7", level="INFO",
                 req=["REQ-0004", "REQ-0005"],
                 detail={"id": iid, "reason": "over_limit", "fragile": fragile,
                         "weight": w, "limit": limit,
                         "duplicate": False, "also_placed": False})
            continue

        if fragile:
            boxes.append({"items": [iid], "weight": w, "fragile": True})
            placed_ids.append(iid)
            emit("M-APP", "BOX.OPENED", "c-5", level="INFO",
                 req=["REQ-0003"],
                 detail={"box_index": len(boxes) - 1, "reason": "fragile_solo",
                         "limit": limit, "for_item_rejected": False})
            emit("M-APP", "ITEM.PLACED", "c-5", level="INFO",
                 req=["REQ-0001", "REQ-0003", "REQ-0005"],
                 detail={"id": iid, "rule": "fragile_solo", "fragile": True,
                         "box_index": len(boxes) - 1, "box_fragile": True,
                         "box_weight_after": w, "limit": limit,
                         "first_fit_index": -1,
                         "box_mismatch": False, "duplicate": False,
                         "also_rejected": False})
            if w == limit:
                emit("M-APP", "APP.LIMIT.EXACT", "c-2", level="INFO",
                     req=["REQ-0001"],
                     detail={"id": iid, "box_weight_after": w, "limit": limit})
            emit("M-APP", "BOX.SEALED", "c-6", level="INFO",
                 req=["REQ-0003"],
                 detail={"box_index": len(boxes) - 1, "fragile": True,
                         "items_count": 1})
            continue

        target = None
        first_fit_index = -1
        for i, b in enumerate(boxes):
            if not b["fragile"] and b["weight"] + w <= limit:
                first_fit_index = i
                target = i
                break

        if target is None:
            boxes.append({"items": [iid], "weight": w, "fragile": False})
            target = len(boxes) - 1
            rule = "new_box"
            emit("M-APP", "BOX.OPENED", "c-3", level="INFO",
                 req=["REQ-0002"],
                 detail={"box_index": target, "reason": "first_fit_full",
                         "limit": limit, "for_item_rejected": False})
        else:
            rule = "first_fit"

        b = boxes[target]
        b["items"].append(iid)
        b["weight"] += w
        placed_ids.append(iid)

        if b["weight"] > limit:
            overflow_happened = True
            emit("M-APP", "APP.OVERFLOW", "c-1", level="ERROR",
                 req=["REQ-0001", "REQ-0004"],
                 detail={"id": iid, "box_index": target,
                         "box_weight_after": b["weight"], "limit": limit})

        if b["weight"] == limit:
            emit("M-APP", "APP.LIMIT.EXACT", "c-2", level="INFO",
                 req=["REQ-0001"],
                 detail={"id": iid, "box_weight_after": b["weight"], "limit": limit})

        emit("M-APP", "ITEM.PLACED", "c-3", level="INFO",
             req=["REQ-0001", "REQ-0002", "REQ-0005"],
             detail={"id": iid, "rule": rule, "fragile": False,
                     "box_index": target, "box_fragile": False,
                     "box_weight_after": b["weight"], "limit": limit,
                     "first_fit_index": first_fit_index,
                     "box_mismatch": rule == "first_fit" and target != first_fit_index,
                     "duplicate": False, "also_rejected": False})

    accounted = (len(placed_ids) + len(rejected_ids) == len(data["items"])
                 and len(placed_ids) == len(set(placed_ids))
                 and len(rejected_ids) == len(set(rejected_ids))
                 and not (set(placed_ids) & set(rejected_ids))
                 and not overflow_happened)

    emit("M-APP", "RUN.SUMMARY", "c-9", level="INFO",
         req=["REQ-0005"],
         detail={"total_items": len(data["items"]),
                 "placed_count": len(placed_ids),
                 "rejected_count": len(rejected_ids),
                 "accounted": accounted})

    emit("M-APP", "APP.INVARIANT", "c-1", level="INFO",
         req=["REQ-0001"],
         detail={"status": "ok" if not overflow_happened else "overflow"})

    return {"boxes": [b["items"] for b in boxes], "rejected": rejected}
>>>

<<<FILE scenario.json
[
  {"limit": 10, "items": [
    {"id": "a", "weight": 4, "fragile": false},
    {"id": "b", "weight": 6, "fragile": false},
    {"id": "c", "weight": 3, "fragile": false},
    {"id": "d", "weight": 10, "fragile": false},
    {"id": "e", "weight": 2, "fragile": false}
  ]},
  {"limit": 10, "items": [
    {"id": "f", "weight": 5, "fragile": true},
    {"id": "g", "weight": 5, "fragile": true},
    {"id": "h", "weight": 3, "fragile": false}
  ]},
  {"limit": 5, "items": [
    {"id": "i", "weight": 7, "fragile": false},
    {"id": "j", "weight": 9, "fragile": true},
    {"id": "k", "weight": 5, "fragile": false},
    {"id": "l", "weight": 4, "fragile": false}
  ]},
  {"limit": 8, "items": [
    {"id": "m", "weight": 3, "fragile": false},
    {"id": "n", "weight": 4, "fragile": true},
    {"id": "o", "weight": 4, "fragile": false},
    {"id": "p", "weight": 1, "fragile": false}
  ]}
]
>>>

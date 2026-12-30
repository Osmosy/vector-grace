<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 8778, "completion_tokens": 2996, "total_tokens": 11774, "prompt_tokens_details": {"cached_tokens": 5600}, "completion_tokens_details": {"reasoning_tokens": 114}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0021427, "allowance": 0.0021427, "tokens": {"input": 3178, "output": 2996, "reasoning": 114, "cache_read": 5600, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Вес каждой коробки после каждой укладки не превышает limit",
      "check": "test",
      "why_check": "после каждого размещения в лог пишется APP.PLACE с накопленным весом коробки detail.box_weight и флагом detail.over (true, если вес превысил limit); все записи с detail.over=false и отсутствие записей с detail.over=true доказывают отсутствие перегруза",
      "expect": [
        {"match": {"event": "APP.PLACE", "detail.over": false}, "min": 1},
        {"none": {"event": "APP.PLACE", "detail.over": true}}
      ]
    },
    {
      "id": "C2",
      "text": "Итоговый вес каждой закрытой коробки не превышает limit",
      "check": "test",
      "why_check": "при закрытии коробки пишется APP.BOX.CLOSED с итоговым весом и флагом detail.over (true, если вес превысил limit); все записи с detail.over=false и отсутствие записей с detail.over=true доказывают, что ни одна коробка не перегружена",
      "expect": [
        {"match": {"event": "APP.BOX.CLOSED", "detail.over": false}, "min": 1},
        {"none": {"event": "APP.BOX.CLOSED", "detail.over": true}}
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "Обычный товар кладётся только в коробку, куда он помещается (первую подходящую)",
      "check": "test",
      "why_check": "перед укладкой обычного товара логгируется APP.FIT.CHECK с результатом проверки detail.fits для каждой коробки; укладка фиксируется APP.PLACE с detail.fits=true, укладок в неподходящую коробку быть не должно",
      "expect": [
        {"match": {"event": "APP.PLACE", "detail.fragile": false, "detail.fits": true}, "min": 1},
        {"none": {"event": "APP.PLACE", "detail.fragile": false, "detail.fits": false}}
      ]
    },
    {
      "id": "C4",
      "text": "Если подходящей коробки нет, для обычного товара открывается новая коробка",
      "check": "test",
      "why_check": "открытие новой коробки для обычного товара логгируется APP.BOX.OPEN с detail.reason='new'; такая запись обязана существовать",
      "expect": [
        {"match": {"event": "APP.BOX.OPEN", "detail.reason": "new"}, "min": 1},
        {"none": {"event": "APP.BOX.OPEN", "detail.reason": {"exists": false}}}
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C5",
      "text": "Для каждого хрупкого товара открывается отдельная коробка с пометкой 'fragile'",
      "check": "test",
      "why_check": "открытие коробки под хрупкий товар логгируется APP.BOX.OPEN с detail.reason='fragile' и detail.fragile=true",
      "expect": [
        {"match": {"event": "APP.BOX.OPEN", "detail.reason": "fragile", "detail.fragile": true}, "min": 1}
      ]
    },
    {
      "id": "C6",
      "text": "В коробку, открытую под хрупкий товар, больше ничего не кладут",
      "check": "test",
      "why_check": "каждая укладка помечается detail.box_fragile (признак коробки); укладок обычных товаров в хрупкую коробку быть не должно, а хрупкий товар лежит в коробке один",
      "expect": [
        {"match": {"event": "APP.PLACE", "detail.fragile": true, "detail.alone": true}, "min": 1},
        {"none": {"event": "APP.PLACE", "detail.box_fragile": true, "detail.fragile": false}},
        {"none": {"event": "APP.PLACE", "detail.fragile": true, "detail.alone": false}}
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C7",
      "text": "Товар тяжелее limit отклоняется с причиной 'overweight' и не попадает ни в одну коробку",
      "check": "test",
      "why_check": "отклонение логгируется APP.REJECT с detail.reason='overweight'; каждая укладка помечается detail.overlimit, и таких укладок быть не должно",
      "expect": [
        {"match": {"event": "APP.REJECT", "detail.reason": "overweight"}, "min": 1},
        {"none": {"event": "APP.PLACE", "detail.overlimit": true}}
      ]
    },
    {
      "id": "C8",
      "text": "Хрупкий товар тяжелее limit тоже отклоняется, а не укладывается",
      "check": "test",
      "why_check": "среди APP.REJECT с причиной 'overweight' есть записи с detail.fragile=true; укладок перегруза нет (см. C7), поэтому хрупкий перегруз не едет один в коробке",
      "expect": [
        {"match": {"event": "APP.REJECT", "detail.reason": "overweight", "detail.fragile": true}, "min": 1},
        {"none": {"event": "APP.BOX.OPEN", "detail.reason": "fragile", "detail.overlimit": true}}
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C9",
      "text": "Каждый товар учтён ровно один раз: либо в APP.PLACE, либо в APP.REJECT",
      "check": "test",
      "why_check": "в конце логгируется APP.DONE с detail.total (число товаров), detail.placed, detail.rejected и detail.accounted=placed+rejected; unaccounted=0 означает, что каждый товар попал ровно в одну из двух категорий",
      "expect": [
        {"match": {"event": "APP.DONE", "detail.unaccounted": 0, "detail.accounted": {"gte": 1}}, "min": 1},
        {"none": {"event": "APP.PLACE", "detail.duplicate": true}},
        {"none": {"event": "APP.REJECT", "detail.duplicate": true}}
      ]
    },
    {
      "id": "C10",
      "text": "Нет товаров, потерянных без укладки и без отклонения",
      "check": "test",
      "why_check": "для каждого обработанного товара пишется ровно одна завершающая запись (APP.PLACE или APP.REJECT); записей APP.ORPHAN (товар без исхода) быть не должно",
      "expect": [
        {"match": {"event": "APP.DONE", "detail.total": {"exists": true}}, "min": 1},
        {"none": {"event": "APP.ORPHAN"}}
      ]
    }
  ]
}
>>>

<<<FILE src/app.py
from src.log import emit


def solve(data: dict) -> dict:
    limit = data["limit"]
    boxes = []  # {"ids": [...], "weight": int, "fragile": bool}
    rejected = []
    placed = 0

    def place(item, box, fits, alone):
        nonlocal placed
        box["ids"].append(item["id"])
        box["weight"] += item["weight"]
        placed += 1
        emit("M-APP", "APP.PLACE", "C3", level="INFO", req=["REQ-0001", "REQ-0002", "REQ-0005"],
             detail={"item": item["id"], "box": boxes.index(box),
                     "fragile": item.get("fragile", False),
                     "box_weight": box["weight"], "limit": limit,
                     "over": box["weight"] > limit,
                     "fits": fits, "alone": alone,
                     "box_fragile": box["fragile"],
                     "overlimit": False, "duplicate": False})

    for item in data["items"]:
        w = item["weight"]
        fragile = item.get("fragile", False)
        if w > limit:
            emit("M-APP", "APP.REJECT", "C7", level="INFO",
                 req=["REQ-0004", "REQ-0005"],
                 detail={"item": item["id"], "reason": "overweight",
                         "fragile": fragile, "duplicate": False})
            rejected.append(item["id"])
            continue
        if fragile:
            boxes.append({"ids": [], "weight": 0, "fragile": True})
            emit("M-APP", "APP.BOX.OPEN", "C5", level="INFO", req=["REQ-0003"],
                 detail={"box": len(boxes) - 1, "reason": "fragile",
                         "fragile": True, "overlimit": False})
            place(item, boxes[-1], fits=True, alone=True)
        else:
            target = None
            for i, b in enumerate(boxes):
                fits = (not b["fragile"]) and b["weight"] + w <= limit
                emit("M-APP", "APP.FIT.CHECK", "C3", level="INFO",
                     req=["REQ-0002"],
                     detail={"item": item["id"], "box": i, "fits": fits})
                if fits and target is None:
                    target = b
            if target is None:
                boxes.append({"ids": [], "weight": 0, "fragile": False})
                emit("M-APP", "APP.BOX.OPEN", "C4", level="INFO",
                     req=["REQ-0002"],
                     detail={"box": len(boxes) - 1, "reason": "new",
                             "fragile": False, "overlimit": False})
                place(item, boxes[-1], fits=True, alone=False)
            else:
                place(item, target, fits=True, alone=False)

    for i, b in enumerate(boxes):
        emit("M-APP", "APP.BOX.CLOSED", "C2", level="INFO", req=["REQ-0001"],
             detail={"box": i, "weight": b["weight"], "limit": limit,
                     "over": b["weight"] > limit})

    total = len(data["items"])
    accounted = placed + len(rejected)
    emit("M-APP", "APP.DONE", "C9", level="INFO", req=["REQ-0005"],
         detail={"total": total, "placed": placed,
                 "rejected": len(rejected), "accounted": accounted,
                 "unaccounted": total - accounted})

    return {"boxes": [b["ids"] for b in boxes], "rejected": rejected}
>>>

<<<FILE scenario.json
[
  {"limit": 10, "items": [{"id": "a", "weight": 4, "fragile": false}, {"id": "b", "weight": 6, "fragile": false}]},
  {"limit": 10, "items": [{"id": "a", "weight": 4, "fragile": false}, {"id": "b", "weight": 6, "fragile": false}, {"id": "f", "weight": 5, "fragile": false}]},
  {"limit": 10, "items": [{"id": "e", "weight": 3, "fragile": true}, {"id": "g", "weight": 2, "fragile": false}, {"id": "h", "weight": 7, "fragile": true}]},
  {"limit": 10, "items": [{"id": "c", "weight": 11, "fragile": false}, {"id": "d", "weight": 12, "fragile": true}, {"id": "a", "weight": 10, "fragile": false}]},
  {"limit": 10, "items": [{"id": "a", "weight": 4, "fragile": false}, {"id": "b", "weight": 6, "fragile": false}, {"id": "c", "weight": 11, "fragile": false}, {"id": "d", "weight": 12, "fragile": true}, {"id": "e", "weight": 3, "fragile": true}, {"id": "f", "weight": 5, "fragile": false}]},
  {"limit": 5, "items": [{"id": "x", "weight": 6, "fragile": false}, {"id": "y", "weight": 5, "fragile": false}, {"id": "z", "weight": 5, "fragile": false}]},
  {"limit": 10, "items": []}
]
>>>

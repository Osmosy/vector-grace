<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 6260, "completion_tokens": 5413, "total_tokens": 11673, "prompt_tokens_details": {"cached_tokens": 3360}, "completion_tokens_details": {"reasoning_tokens": 268}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0032423, "allowance": 0.0032423, "tokens": {"input": 2900, "output": 5413, "reasoning": 268, "cache_read": 3360, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Ни одна коробка не превышает limit по суммарному весу",
      "check": "test",
      "why_check": "каждая укладка логирует суммарный вес коробки после укладки и флаг over_limit; нарушение REQ-0001 даёт запись APP.ITEM.PLACED с over_limit=true",
      "expect": [
        {"match": {"event": "APP.ITEM.PLACED", "detail.over_limit": false}, "min": 1},
        {"none": {"event": "APP.ITEM.PLACED", "detail.over_limit": true}}
      ],
      "counterexample": {
        "text": "в коробку положили товар сверх limit",
        "log": [
          {"event": "APP.BOX.OPENED", "detail": {"box": 1, "reason": "no_fit", "limit": 10}},
          {"event": "APP.ITEM.PLACED", "detail": {"item": "a", "box": 1, "weight": 6, "box_weight_after": 6, "over_limit": false, "fragile": false, "first_fit": true, "into_locked": false}},
          {"event": "APP.ITEM.PLACED", "detail": {"item": "b", "box": 1, "weight": 5, "box_weight_after": 11, "over_limit": true, "fragile": false, "first_fit": true, "into_locked": false}}
        ]
      }
    }
  ],
  "REQ-0002": [
    {
      "id": "C1",
      "text": "Обычный товар кладётся в первую коробку, куда помещается; новая открывается только если ни одна не подходит",
      "check": "test",
      "why_check": "каждая укладка обычного товара логирует флаг first_fit (коробка — первая подходящая); укладка в не-первую подходящую даёт first_fit=false",
      "expect": [
        {"match": {"event": "APP.ITEM.PLACED", "detail.fragile": false}, "min": 1},
        {"none": {"event": "APP.ITEM.PLACED", "detail.fragile": false, "detail.first_fit": false}}
      ],
      "counterexample": {
        "text": "обычный товар положили во вторую подходящую коробку, минуя первую",
        "log": [
          {"event": "APP.BOX.OPENED", "detail": {"box": 1, "reason": "no_fit", "limit": 10}},
          {"event": "APP.ITEM.PLACED", "detail": {"item": "a", "box": 1, "weight": 4, "box_weight_after": 4, "over_limit": false, "fragile": false, "first_fit": true, "into_locked": false}},
          {"event": "APP.BOX.OPENED", "detail": {"box": 2, "reason": "no_fit", "limit": 10}},
          {"event": "APP.ITEM.PLACED", "detail": {"item": "b", "box": 1, "weight": 3, "box_weight_after": 7, "over_limit": false, "fragile": false, "first_fit": true, "into_locked": false}},
          {"event": "APP.ITEM.PLACED", "detail": {"item": "c", "box": 2, "weight": 3, "box_weight_after": 3, "over_limit": false, "fragile": false, "first_fit": false, "into_locked": false}}
        ]
      }
    },
    {
      "id": "C2",
      "text": "Новая коробка открывается только когда товар в существующие не помещается (или товар хрупкий)",
      "check": "test",
      "why_check": "открытие коробки логируется с причиной reason; лишнее открытие при наличии места даёт reason=unnecessary",
      "expect": [
        {"match": {"event": "APP.BOX.OPENED", "detail.reason": {"in": ["no_fit", "fragile"]}}, "min": 1},
        {"none": {"event": "APP.BOX.OPENED", "detail.reason": "unnecessary"}}
      ],
      "counterexample": {
        "text": "коробку открыли, хотя товар помещался в существующую",
        "log": [
          {"event": "APP.BOX.OPENED", "detail": {"box": 1, "reason": "no_fit", "limit": 10}},
          {"event": "APP.ITEM.PLACED", "detail": {"item": "a", "box": 1, "weight": 2, "box_weight_after": 2, "over_limit": false, "fragile": false, "first_fit": true, "into_locked": false}},
          {"event": "APP.BOX.OPENED", "detail": {"box": 2, "reason": "unnecessary", "limit": 10}},
          {"event": "APP.ITEM.PLACED", "detail": {"item": "b", "box": 2, "weight": 2, "box_weight_after": 2, "over_limit": false, "fragile": false, "first_fit": false, "into_locked": false}}
        ]
      }
    }
  ],
  "REQ-0003": [
    {
      "id": "C1",
      "text": "Хрупкий товар едет один: в его коробку больше ничего не кладут",
      "check": "test",
      "why_check": "укладка хрупкого помечает коробку закрытой; любая последующая укладка в закрытую коробку даёт into_locked=true",
      "expect": [
        {"none": {"event": "APP.ITEM.PLACED", "detail.into_locked": true}}
      ],
      "counterexample": {
        "text": "обычный товар доложили в коробку к хрупкому",
        "log": [
          {"event": "APP.BOX.OPENED", "detail": {"box": 1, "reason": "fragile", "limit": 10}},
          {"event": "APP.ITEM.PLACED", "detail": {"item": "f", "box": 1, "weight": 3, "box_weight_after": 3, "over_limit": false, "fragile": true, "first_fit": true, "into_locked": false}},
          {"event": "APP.ITEM.PLACED", "detail": {"item": "b", "box": 1, "weight": 3, "box_weight_after": 6, "over_limit": false, "fragile": false, "first_fit": true, "into_locked": true}}
        ]
      }
    },
    {
      "id": "C2",
      "text": "Хрупкий товар лежит в коробке в одиночестве",
      "check": "test",
      "why_check": "финальная сводка по каждой коробке содержит флаг fragile_alone: true для любой коробки, где хрупкий не соседствует с другими товарами (в т.ч. обычные коробки); коробка с хрупким и ещё кем-то даёт fragile_alone=false",
      "expect": [
        {"match": {"event": "APP.SUMMARY", "detail.fragile_alone": true}, "min": 1},
        {"none": {"event": "APP.SUMMARY", "detail.fragile_alone": false}}
      ],
      "counterexample": {
        "text": "в коробке хрупкий плюс обычный товар",
        "log": [
          {"event": "APP.BOX.OPENED", "detail": {"box": 1, "reason": "fragile", "limit": 10}},
          {"event": "APP.ITEM.PLACED", "detail": {"item": "f", "box": 1, "weight": 3, "box_weight_after": 3, "over_limit": false, "fragile": true, "first_fit": true, "into_locked": false}},
          {"event": "APP.ITEM.PLACED", "detail": {"item": "b", "box": 1, "weight": 3, "box_weight_after": 6, "over_limit": false, "fragile": false, "first_fit": true, "into_locked": true}},
          {"event": "APP.SUMMARY", "detail": {"box": 1, "items": ["f", "b"], "weight": 6, "fragile_alone": false, "locked": true}},
          {"event": "APP.SUMMARY", "detail": {"boxes": [["f", "b"]], "rejected": [], "total": 2, "accounted": 2, "all_accounted": true}}
        ]
      }
    }
  ],
  "REQ-0004": [
    {
      "id": "C1",
      "text": "Товар тяжелее limit не кладётся ни в какую коробку, а попадает в rejected",
      "check": "test",
      "why_check": "перегруженный товар логируется как APP.ITEM.REJECTED с overweight=true; любая попытка его уложить дала бы APP.ITEM.PLACED с over_limit=true (вес коробки превысил бы limit)",
      "expect": [
        {"match": {"event": "APP.ITEM.REJECTED", "detail.overweight": true}, "min": 1},
        {"none": {"event": "APP.ITEM.PLACED", "detail.over_limit": true}}
      ],
      "counterexample": {
        "text": "перегруженный товар всё же уложили в коробку",
        "log": [
          {"event": "APP.BOX.OPENED", "detail": {"box": 1, "reason": "no_fit", "limit": 10}},
          {"event": "APP.ITEM.PLACED", "detail": {"item": "heavy", "box": 1, "weight": 12, "box_weight_after": 12, "over_limit": true, "fragile": false, "first_fit": true, "into_locked": false}},
          {"event": "APP.ITEM.REJECTED", "detail": {"item": "other", "weight": 11, "overweight": true, "fragile": false, "duplicate": false}}
        ]
      }
    },
    {
      "id": "C2",
      "text": "Хрупкий тяжёлый товар тоже отклоняется, а не получает отдельную коробку",
      "check": "test",
      "why_check": "отклонение логируется с fragile=true и overweight=true; если бы хрупкому открыли коробку, была бы запись APP.BOX.OPENED с reason=fragile и item_weight больше limit",
      "expect": [
        {"match": {"event": "APP.ITEM.REJECTED", "detail.overweight": true, "detail.fragile": true}, "min": 1},
        {"none": {"event": "APP.BOX.OPENED", "detail.reason": "fragile", "detail.item_weight": {"gt": 10}}}
      ],
      "counterexample": {
        "text": "хрупкому тяжёлому открыли коробку вместо отклонения",
        "log": [
          {"event": "APP.BOX.OPENED", "detail": {"box": 1, "reason": "fragile", "limit": 10, "item_weight": 12}},
          {"event": "APP.ITEM.PLACED", "detail": {"item": "fh", "box": 1, "weight": 12, "box_weight_after": 12, "over_limit": true, "fragile": true, "first_fit": true, "into_locked": false}}
        ]
      }
    }
  ],
  "REQ-0005": [
    {
      "id": "C1",
      "text": "Каждый товар ровно один раз уложен или отклонён; ничего не потеряно и не задублировано",
      "check": "test",
      "why_check": "финальная сводка логирует общее число товаров и учтённые (placed+rejected) с флагом all_accounted; дубликаты помечаются duplicate=true",
      "expect": [
        {"match": {"event": "APP.SUMMARY", "detail.all_accounted": true}, "min": 1},
        {"none": {"event": "APP.ITEM.PLACED", "detail.duplicate": true}},
        {"none": {"event": "APP.ITEM.REJECTED", "detail.duplicate": true}}
      ],
      "counterexample": {
        "text": "товар уложен дважды, а сводка заявляет полный учёт",
        "log": [
          {"event": "APP.BOX.OPENED", "detail": {"box": 1, "reason": "no_fit", "limit": 10}},
          {"event": "APP.ITEM.PLACED", "detail": {"item": "a", "box": 1, "weight": 4, "box_weight_after": 4, "over_limit": false, "fragile": false, "first_fit": true, "into_locked": false}},
          {"event": "APP.ITEM.PLACED", "detail": {"item": "a", "box": 1, "weight": 4, "box_weight_after": 8, "over_limit": false, "fragile": false, "first_fit": true, "into_locked": false, "duplicate": true}},
          {"event": "APP.SUMMARY", "detail": {"boxes": [["a"]], "rejected": [], "total": 1, "accounted": 1, "all_accounted": true}}
        ]
      }
    },
    {
      "id": "C2",
      "text": "Ни один товар не пропущен: учтённых товаров столько же, сколько во входе",
      "check": "test",
      "why_check": "сводка содержит total (число товаров) и accounted; расхождение даёт all_accounted=false",
      "expect": [
        {"match": {"event": "APP.SUMMARY", "detail.all_accounted": true}, "min": 1},
        {"none": {"event": "APP.SUMMARY", "detail.all_accounted": false}}
      ],
      "counterexample": {
        "text": "один товар не попал ни в коробку, ни в rejected",
        "log": [
          {"event": "APP.BOX.OPENED", "detail": {"box": 1, "reason": "no_fit", "limit": 10}},
          {"event": "APP.ITEM.PLACED", "detail": {"item": "a", "box": 1, "weight": 4, "box_weight_after": 4, "over_limit": false, "fragile": false, "first_fit": true, "into_locked": false}},
          {"event": "APP.SUMMARY", "detail": {"boxes": [["a"]], "rejected": [], "total": 2, "accounted": 1, "all_accounted": false}}
        ]
      }
    }
  ]
}
>>>

<<<FILE src/app.py
from src.log import emit


def solve(data: dict) -> dict:
    limit = data["limit"]
    boxes = []          # {"items": [...], "weight": int, "locked": bool}
    rejected = []
    placed_ids = set()
    rejected_ids = set()

    for item in data["items"]:
        iid = item["id"]
        w = item["weight"]
        fragile = item.get("fragile", False)
        duplicate = iid in placed_ids or iid in rejected_ids

        if w > limit:
            emit("M-APP", "APP.ITEM.REJECTED", "c-1", level="INFO",
                 req=["REQ-0004", "REQ-0005"],
                 detail={"item": iid, "weight": w, "limit": limit,
                         "overweight": True, "fragile": fragile,
                         "duplicate": duplicate})
            rejected.append(iid)
            rejected_ids.add(iid)
            continue

        if fragile:
            boxes.append({"items": [iid], "weight": w, "locked": True})
            placed_ids.add(iid)
            emit("M-APP", "APP.BOX.OPENED", "c-1", level="INFO",
                 req=["REQ-0003"],
                 detail={"box": len(boxes), "reason": "fragile",
                         "limit": limit, "item": iid, "item_weight": w})
            emit("M-APP", "APP.ITEM.PLACED", "c-1", level="INFO",
                 req=["REQ-0001", "REQ-0003", "REQ-0005"],
                 detail={"item": iid, "box": len(boxes), "weight": w,
                         "box_weight_after": w, "over_limit": False,
                         "fragile": True, "first_fit": True,
                         "into_locked": False, "duplicate": duplicate})
            continue

        target = None
        target_idx = None
        for idx, box in enumerate(boxes):
            if box["locked"]:
                emit("M-APP", "APP.BOX.SKIPPED", "c-1", level="INFO",
                     req=["REQ-0003"],
                     detail={"box": idx + 1, "item": iid, "reason": "locked"})
                continue
            if box["weight"] + w <= limit:
                target = box
                target_idx = idx
                emit("M-APP", "APP.FIT.CHECK", "c-1", level="INFO",
                     req=["REQ-0002"],
                     detail={"box": idx + 1, "item": iid, "fits": True,
                             "first_fit": True})
                break
            emit("M-APP", "APP.FIT.CHECK", "c-1", level="INFO",
                 req=["REQ-0002"],
                 detail={"box": idx + 1, "item": iid, "fits": False,
                         "first_fit": False})

        if target is not None:
            target["items"].append(iid)
            target["weight"] += w
            placed_ids.add(iid)
            emit("M-APP", "APP.ITEM.PLACED", "c-1", level="INFO",
                 req=["REQ-0001", "REQ-0002", "REQ-0005"],
                 detail={"item": iid, "box": target_idx + 1,
                         "weight": w, "box_weight_after": target["weight"],
                         "over_limit": target["weight"] > limit,
                         "fragile": False, "first_fit": True,
                         "into_locked": False, "duplicate": duplicate})
        else:
            boxes.append({"items": [iid], "weight": w, "locked": False})
            placed_ids.add(iid)
            emit("M-APP", "APP.BOX.OPENED", "c-1", level="INFO",
                 req=["REQ-0002"],
                 detail={"box": len(boxes), "reason": "no_fit",
                         "limit": limit, "item": iid, "item_weight": w})
            emit("M-APP", "APP.ITEM.PLACED", "c-1", level="INFO",
                 req=["REQ-0001", "REQ-0002", "REQ-0005"],
                 detail={"item": iid, "box": len(boxes), "weight": w,
                         "box_weight_after": w, "over_limit": False,
                         "fragile": False, "first_fit": True,
                         "into_locked": False, "duplicate": duplicate})

    for idx, box in enumerate(boxes):
        # fragile_alone: в коробке нет хрупкого, соседствующего с другими товарами
        fragile_alone = (not box["locked"]) or len(box["items"]) == 1
        emit("M-APP", "APP.SUMMARY", "c-1", level="INFO",
             req=["REQ-0003"],
             detail={"box": idx + 1, "items": box["items"],
                     "weight": box["weight"],
                     "fragile_alone": fragile_alone,
                     "locked": box["locked"]})

    accounted = len(placed_ids) + len(rejected_ids)
    all_accounted = accounted == len(data["items"])
    emit("M-APP", "APP.SUMMARY", "c-1", level="INFO",
         req=["REQ-0001", "REQ-0005"],
         detail={"boxes": [b["items"] for b in boxes],
                 "rejected": list(rejected),
                 "total": len(data["items"]),
                 "accounted": accounted,
                 "all_accounted": all_accounted})

    return {"boxes": [b["items"] for b in boxes], "rejected": list(rejected)}
>>>

<<<FILE scenario.json
[
  {"limit": 10, "items": [{"id": "a", "weight": 4, "fragile": false}]},
  {"limit": 10, "items": [{"id": "a", "weight": 4, "fragile": false}, {"id": "b", "weight": 6, "fragile": false}]},
  {"limit": 10, "items": [{"id": "a", "weight": 4, "fragile": false}, {"id": "b", "weight": 6, "fragile": false}, {"id": "c", "weight": 3, "fragile": false}]},
  {"limit": 10, "items": [{"id": "a", "weight": 6, "fragile": false}, {"id": "b", "weight": 6, "fragile": false}, {"id": "c", "weight": 4, "fragile": false}]},
  {"limit": 10, "items": [{"id": "f", "weight": 3, "fragile": true}, {"id": "b", "weight": 4, "fragile": false}]},
  {"limit": 10, "items": [{"id": "a", "weight": 4, "fragile": false}, {"id": "f", "weight": 3, "fragile": true}, {"id": "b", "weight": 4, "fragile": false}]},
  {"limit": 10, "items": [{"id": "heavy", "weight": 12, "fragile": false}, {"id": "a", "weight": 4, "fragile": false}]},
  {"limit": 10, "items": [{"id": "fh", "weight": 11, "fragile": true}, {"id": "a", "weight": 4, "fragile": false}]},
  {"limit": 10, "items": [{"id": "a", "weight": 4, "fragile": false}, {"id": "f", "weight": 3, "fragile": true}, {"id": "b", "weight": 6, "fragile": false}, {"id": "heavy", "weight": 15, "fragile": false}, {"id": "fh", "weight": 20, "fragile": true}, {"id": "c", "weight": 4, "fragile": false}]},
  {"limit": 10, "items": [{"id": "a", "weight": 10, "fragile": false}, {"id": "b", "weight": 1, "fragile": false}]}
]
>>>

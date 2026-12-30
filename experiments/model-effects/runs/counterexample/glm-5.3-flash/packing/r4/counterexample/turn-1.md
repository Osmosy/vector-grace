<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 823, "completion_tokens": 3779, "total_tokens": 4602, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 552}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00201295, "allowance": 0.00201295, "tokens": {"input": 823, "output": 3779, "reasoning": 552, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Ни одна коробка не превышает limit по суммарному весу",
      "check": "test",
      "why_check": "каждая укладка логирует суммарный вес коробки после укладки и флаг over_limit; нарушение REQ-0001 даёт запись с over_limit=true",
      "expect": [
        {"match": {"event": "APP.ITEM.PLACED", "detail.over_limit": false}, "min": 1},
        {"none": {"event": "APP.ITEM.PLACED", "detail.over_limit": true}},
        {"none": {"event": "APP.BOX.OPENED", "detail.over_limit": true}}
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
      "why_check": "финальная сводка по коробкам содержит флаг fragile_alone; коробка с хрупким и ещё кем-то даёт fragile_alone=false",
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
          {"event": "APP.SUMMARY", "detail": {"boxes": [["f", "b"]], "rejected": [], "fragile_alone": false}}
        ]
      }
    }
  ],
  "REQ-0004": [
    {
      "id": "C1",
      "text": "Товар тяжелее limit не кладётся ни в какую коробку, а попадает в rejected",
      "check": "test",
      "why_check": "перегруженный товар логируется как APP.ITEM.REJECTED с overweight=true; любая попытка его уложить дала бы placed с overweight=true",
      "expect": [
        {"match": {"event": "APP.ITEM.REJECTED", "detail.overweight": true}, "min": 1},
        {"none": {"event": "APP.ITEM.PLACED", "detail.overweight": true}}
      ],
      "counterexample": {
        "text": "перегруженный товар всё же уложили в коробку",
        "log": [
          {"event": "APP.BOX.OPENED", "detail": {"box": 1, "reason": "no_fit", "limit": 10}},
          {"event": "APP.ITEM.PLACED", "detail": {"item": "heavy", "box": 1, "weight": 12, "box_weight_after": 12, "over_limit": true, "fragile": false, "first_fit": true, "into_locked": false}},
          {"event": "APP.ITEM.REJECTED", "detail": {"item": "other", "weight": 11, "overweight": true, "fragile": false}}
        ]
      }
    },
    {
      "id": "C2",
      "text": "Хрупкий тяжёлый товар тоже отклоняется, а не получает отдельную коробку",
      "check": "test",
      "why_check": "отклонение логируется с fragile=true и overweight=true; если бы хрупкому открыли коробку, была бы запись APP.BOX.OPENED с reason=fragile для этого товара",
      "expect": [
        {"match": {"event": "APP.ITEM.REJECTED", "detail.overweight": true, "detail.fragile": true}, "min": 1},
        {"none": {"event": "APP.BOX.OPENED", "detail.reason": "fragile", "detail.item_weight": {"gte": 11}}}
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
          {"event": "APP.SUMMARY", "detail": {"boxes": [["a"]], "rejected": [], "all_accounted": true, "fragile_alone": true}}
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
          {"event": "APP.SUMMARY", "detail": {"boxes": [["a"]], "rejected": [], "all_accounted": false, "fragile_alone": true}}
        ]
      }
    }
  ]
}
>>>


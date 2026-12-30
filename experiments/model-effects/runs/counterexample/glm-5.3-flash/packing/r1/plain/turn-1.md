<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 677, "completion_tokens": 3220, "total_tokens": 3897, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 1454}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00171155, "allowance": 0.00171155, "tokens": {"input": 677, "output": 3220, "reasoning": 1454, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Ни одна укладка не превышает лимит: в логе нет размещения, после которого вес коробки больше limit",
      "check": "test",
      "why_check": "при каждом ITEM.PLACED фиксируются вес коробки после укладки (box_weight_after), лимит и булев флаг over_limit; условие none отсекает любое превышение",
      "expect": [
        {"match": {"event": "ITEM.PLACED", "detail.over_limit": false}, "min": 1},
        {"none": {"event": "ITEM.PLACED", "detail.over_limit": true}},
        {"none": {"event": "ITEM.PLACED", "detail.box_weight_after": {"gt": {"detail.limit": "limit"}}}},
        {"match": {"event": "BOX.OPENED", "detail.limit": {"exists": true}}, "min": 1}
      ]
    },
    {
      "id": "C2",
      "text": "Ровно limit разрешён: укладка, доводящая коробку точно до лимита, не помечается как превышение и происходит",
      "check": "test",
      "why_check": "если тест с товаром весом ровно limit проходит, в логе есть ITEM.PLACED с box_weight_after == limit и over_limit == false",
      "expect": [
        {"match": {"event": "ITEM.PLACED", "detail.box_weight_after": {"eq": {"detail.limit": "limit"}}, "detail.over_limit": false}, "min": 1}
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
      "why_check": "ITEM.REJECTED с reason=over_limit обязан быть; размещение перегруженного товара невозможно, так как превышение веса при укладке запрещено (см. C1), а причина отклонения иная чем over_limit — запрещена",
      "expect": [
        {"match": {"event": "ITEM.REJECTED", "detail.reason": "over_limit"}, "min": 1},
        {"none": {"event": "ITEM.REJECTED", "detail.reason": {"in": ["fragile", "unknown", "none"]}}},
        {"none": {"event": "ITEM.PLACED", "detail.over_limit": true}}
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


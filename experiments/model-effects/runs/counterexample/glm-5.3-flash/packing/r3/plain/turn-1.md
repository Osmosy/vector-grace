<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 677, "completion_tokens": 1453, "total_tokens": 2130, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 40}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00082805, "allowance": 0.00082805, "tokens": {"input": 677, "output": 1453, "reasoning": 40, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Вес каждой коробки не превышает limit",
      "check": "test",
      "why_check": "при каждом размещении логируется суммарный вес коробки; отсутствие записей с весом больше limit доказывает соблюдение лимита",
      "expect": [
        {"match": {"event": "APP.ITEM.PLACED", "detail.box_total": {"exists": true}}, "min": 1},
        {"none": {"event": "APP.ITEM.PLACED", "detail.box_total": {"gt": {"$ref": "limit"}}}}
      ]
    },
    {
      "id": "C2",
      "text": "Коробка с весом ровно limit допустима",
      "check": "test",
      "why_check": "тест-кейс с товаром веса ровно limit завершается размещением, а не отклонением",
      "expect": [
        {"match": {"event": "APP.ITEM.PLACED", "detail.box_total": {"eq": {"$ref": "limit"}}}, "min": 1},
        {"none": {"event": "APP.ITEM.REJECTED", "detail.reason": "over_limit"}}
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "Обычный товар кладётся в первую подходящую существующую коробку",
      "check": "test",
      "why_check": "при размещении логируется индекс выбранной коробки; для обычного товара, помещающегося в существующую коробку, не должно быть события открытия новой",
      "expect": [
        {"match": {"event": "APP.ITEM.PLACED", "detail.fragile": false, "detail.box_index": {"gte": 0}}, "min": 1},
        {"none": {"event": "APP.BOX.OPEN", "detail.for_item": {"eq": {"$ref": "ordinary_item_id"}}, "detail.reason": "no_fit"}}
      ]
    },
    {
      "id": "C4",
      "text": "Если обычный товар никуда не помещается, открывается новая коробка",
      "check": "test",
      "why_check": "лог содержит событие открытия новой коробки с причиной no_fit непосредственно перед размещением товара",
      "expect": [
        {"match": {"event": "APP.BOX.OPEN", "detail.reason": "no_fit"}, "min": 1},
        {"match": {"event": "APP.ITEM.PLACED", "detail.box_index": {"eq": {"$ref": "new_box_index"}}}, "min": 1}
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
      "why_check": "коробка закрывается сразу после размещения хрупкого товара; отсутствие последующих размещений в неё доказывает одиночность",
      "expect": [
        {"match": {"event": "APP.BOX.CLOSED", "detail.reason": "fragile"}, "min": 1},
        {"none": {"event": "APP.ITEM.PLACED", "detail.box_index": {"eq": {"$ref": "fragile_box_index"}}}}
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
        {"none": {"event": "APP.ITEM.PLACED", "detail.id": {"eq": {"$ref": "overweight_id"}}}}
      ]
    },
    {
      "id": "C8",
      "text": "Хрупкий товар тяжелее limit тоже отклоняется, а не укладывается",
      "check": "test",
      "why_check": "для перегруженного хрупкого товара нет события открытия коробки с причиной fragile",
      "expect": [
        {"match": {"event": "APP.ITEM.REJECTED", "detail.reason": "over_limit", "detail.fragile": true}, "min": 1},
        {"none": {"event": "APP.BOX.OPEN", "detail.reason": "fragile", "detail.for_item": {"eq": {"$ref": "overweight_fragile_id"}}}}
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C9",
      "text": "Каждый товар либо размещён, либо отклонён, ровно один раз",
      "check": "test",
      "why_check": "число событий PLACED плюс REJECTED равно числу товаров, и id не повторяются",
      "expect": [
        {"match": {"event": "APP.ITEM.PLACED"}, "min": 1},
        {"match": {"event": "APP.SUMMARY", "detail.placed_plus_rejected": {"eq": {"$ref": "items_count"}}, "detail.duplicate_ids": 0}, "min": 1}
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


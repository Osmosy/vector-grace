<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 677, "completion_tokens": 1339, "total_tokens": 2016, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 23}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00077105, "allowance": 0.00077105, "tokens": {"input": 677, "output": 1339, "reasoning": 23, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
```json
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Вес коробки после каждой укладки не превышает limit",
      "check": "test",
      "why_check": "каждая укладка пишет суммарный вес коробки; условие lte limit на всех записях укладки доказывает REQ-0001",
      "expect": [
        {"match": {"event": "BOX.PUT", "detail.box_total": {"exists": true}}, "min": 1},
        {"none": {"event": "BOX.PUT", "detail.box_total": {"gt": {"ref": "limit"}}}}
      ]
    },
    {
      "id": "C2",
      "text": "Коробка с весом ровно limit разрешена (не отклоняется)",
      "check": "test",
      "why_check": "если коробка заполнена ровно до limit, укладка фиксируется как успешная, а товар не попадает в rejected",
      "expect": [
        {"match": {"event": "BOX.PUT", "detail.box_total": {"eq": {"ref": "limit"}}}, "min": 0},
        {"none": {"event": "ITEM.REJECT", "detail.reason": {"in": ["box_full_at_limit"]}}}
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "Обычный товар кладётся в первую подходящую коробку",
      "check": "test",
      "why_check": "запись укладки содержит индекс выбранной коробки; для товара, помещающегося в уже открытую коробку, индекс должен быть меньше числа открытых на тот момент коробок",
      "expect": [
        {"match": {"event": "BOX.PUT", "detail.fragile": false, "detail.box_index": {"exists": true}}, "min": 1},
        {"none": {"event": "BOX.PUT", "detail.fragile": false, "detail.reused_existing": false, "detail.existing_fit_available": true}}
      ]
    },
    {
      "id": "C4",
      "text": "Если подходящей коробки нет, открывается новая",
      "check": "test",
      "why_check": "событие открытия новой коробки для обычного товара видно в логе",
      "expect": [
        {"match": {"event": "BOX.OPEN", "detail.reason": "no_fit_for_regular"}, "min": 0}
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C5",
      "text": "Хрупкий товар едет один в новой коробке",
      "check": "test",
      "why_check": "для хрупкого товара открывается новая коробка с причиной fragile, и в эту коробку больше нет укладок",
      "expect": [
        {"match": {"event": "BOX.OPEN", "detail.reason": "fragile", "detail.item_fragile": true}, "min": 0},
        {"none": {"event": "BOX.PUT", "detail.fragile": false, "detail.box_opened_for": "fragile"}}
      ]
    },
    {
      "id": "C6",
      "text": "В коробку, открытую под хрупкий товар, кладётся ровно один товар",
      "check": "test",
      "why_check": "после закрытия хрупкой коробки в неё не было второй укладки; счётчик товаров в коробке равен 1",
      "expect": [
        {"match": {"event": "BOX.CLOSE", "detail.reason": "fragile", "detail.items_count": 1}, "min": 0},
        {"none": {"event": "BOX.CLOSE", "detail.reason": "fragile", "detail.items_count": {"gt": 1}}}
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C7",
      "text": "Товар тяжелее limit попадает в rejected",
      "check": "test",
      "why_check": "событие отклонения с причиной overweight и весом больше limit обязано присутствовать для такого товара",
      "expect": [
        {"match": {"event": "ITEM.REJECT", "detail.reason": "overweight", "detail.weight": {"gt": {"ref": "limit"}}}, "min": 0}
      ]
    },
    {
      "id": "C8",
      "text": "Перегруженный товар не кладётся ни в одну коробку",
      "check": "test",
      "why_check": "для товара с weight больше limit не должно быть события укладки",
      "expect": [
        {"none": {"event": "BOX.PUT", "detail.weight": {"gt": {"ref": "limit"}}}}
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C9",
      "text": "Каждый товар либо уложен, либо отклонён, ровно один раз",
      "check": "test",
      "why_check": "сумма событий BOX.PUT и ITEM.REJECT по каждому id равна 1; дубликаты видны как повторные события",
      "expect": [
        {"match": {"event": "ITEM.DONE", "detail.outcome": {"in": ["boxed", "rejected"]}, "detail.occurrences": 1}, "min": 1},
        {"none": {"event": "ITEM.DONE", "detail.outcome": {"in": ["boxed", "rejected"]}, "detail.occurrences": {"ne": 1}}},
        {"none": {"event": "ITEM.DONE", "detail.outcome": "neither"}}
      ]
    }
  ]
}
>>>
```

Файл готов. Замечание: условия `{"ref": "limit"}` — ссылка на входной `data["limit"]`; если формат не поддерживает ссылки, их можно заменить на конкретное значение из теста.

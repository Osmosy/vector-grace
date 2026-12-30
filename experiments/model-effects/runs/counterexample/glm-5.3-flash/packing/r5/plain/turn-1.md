<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 677, "completion_tokens": 1590, "total_tokens": 2267, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 685}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00089655, "allowance": 0.00089655, "tokens": {"input": 677, "output": 1590, "reasoning": 685, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
```json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Ни одна коробка не превышает limit: вес коробки после каждой укладки не больше limit",
      "check": "test",
      "why_check": "после каждой укладки в лог пишется накопленный вес коробки; отсутствие записей с весом больше limit доказывает REQ-0001",
      "expect": [
        {"match": {"event": "APP.ITEM.PLACED", "detail.box_weight": {"gte": 0}}, "min": 1},
        {"none": {"event": "APP.ITEM.PLACED", "detail.box_weight": {"gt": 10}}},
        {"none": {"event": "APP.BOX.SEALED", "detail.weight": {"gt": 10}}}
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C2",
      "text": "Обычный товар попадает в существующую подходящую коробку, иначе открывается новая; обычный товар не отклоняется",
      "check": "test",
      "why_check": "при укладке обычного товара в лог пишется номер коробки и причина открытия новой (no_fit); обычные товары никогда не попадают в rejected",
      "expect": [
        {"match": {"event": "APP.ITEM.PLACED", "detail.fragile": false}, "min": 1},
        {"none": {"event": "APP.ITEM.REJECTED", "detail.fragile": {"ne": false}}},
        {"none": {"event": "APP.BOX.OPENED", "detail.reason": {"in": ["error", "skip_existing"]}}}
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C3",
      "text": "Хрупкий товар едет один: для него открывается новая коробка, и в коробке с хрупким товаром ровно один предмет",
      "check": "test",
      "why_check": "открытие коробки под хрупкий товар помечается reason=fragile, а при закрытии коробки пишется число предметов; коробки с хрупким товаром должны иметь ровно 1 предмет",
      "expect": [
        {"match": {"event": "APP.BOX.OPENED", "detail.reason": "fragile"}, "min": 1},
        {"none": {"event": "APP.BOX.SEALED", "detail.fragile": true, "detail.count": {"ne": 1}}}
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C4",
      "text": "Товар тяжелее limit отклоняется и никогда не укладывается, даже если хрупкий",
      "check": "test",
      "why_check": "отклонение пишется событием APP.ITEM.REJECTED с весом товара; укладка тяжёлого товара отсутствует в логе",
      "expect": [
        {"match": {"event": "APP.ITEM.REJECTED", "detail.weight": {"gt": 10}}, "min": 1},
        {"none": {"event": "APP.ITEM.PLACED", "detail.weight": {"gt": 10}}}
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C5",
      "text": "Каждый товар разрешается ровно один раз: либо уложен, либо отклонён, без третьих исходов",
      "check": "test",
      "why_check": "для каждого товара пишется ровно одна итоговая запись APP.ITEM.RESOLVED с исходом placed или rejected; исходы вне этого множества запрещены",
      "expect": [
        {"match": {"event": "APP.ITEM.RESOLVED", "detail.outcome": "placed"}, "min": 1},
        {"none": {"event": "APP.ITEM.RESOLVED", "detail.outcome": {"not_in": ["placed", "rejected"]}}},
        {"none": {"event": "APP.ITEM.RESOLVED", "detail.item": {"exists": false}}}
      ]
    }
  ]
}
```

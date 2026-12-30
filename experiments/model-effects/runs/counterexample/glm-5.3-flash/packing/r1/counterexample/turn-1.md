<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 823, "completion_tokens": 2269, "total_tokens": 3092, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 21}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00125795, "allowance": 0.00125795, "tokens": {"input": 823, "output": 2269, "reasoning": 21, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Вес коробки после каждой укладки не превышает limit",
      "check": "test",
      "why_check": "каждая укладка пишет event BOX.PUT с detail.box_total (вес коробки после укладки) и detail.limit; проверяем, что ни одна запись не имеет box_total > limit",
      "expect": [
        {"match": {"event": "BOX.PUT", "detail.limit": {"exists": true}, "detail.box_total": {"exists": true}}, "min": 1},
        {"none": {"event": "BOX.PUT", "detail.box_total": {"gt": {"field": "detail.limit"}}}}
      ],
      "counterexample": {
        "text": "в коробку с limit=10 положили товар весом 4 при уже занятых 8: total=12",
        "log": [
          {"event": "BOX.OPEN", "detail": {"box": 0, "limit": 10}},
          {"event": "BOX.PUT", "detail": {"box": 0, "item": "a", "weight": 8, "box_total": 8, "limit": 10}},
          {"event": "BOX.PUT", "detail": {"box": 0, "item": "b", "weight": 4, "box_total": 12, "limit": 10}}
        ]
      }
    }
  ],
  "REQ-0002": [
    {
      "id": "C2",
      "text": "Обычный товар кладётся в первую по порядку коробку, куда помещается; иначе открывается новая",
      "check": "test",
      "why_check": "BOX.PUT обычного товара содержит detail.box (индекс выбранной коробки) и detail.first_fit_ok; проверяем, что выбранная коробка — минимальный индекс из существующих, куда товар влезает, и что при невозможности укладки перед укладкой есть BOX.OPEN с индексом, равным box",
      "expect": [
        {"match": {"event": "BOX.PUT", "detail.fragile": false, "detail.box": {"exists": true}}, "min": 1},
        {"none": {"event": "BOX.PUT", "detail.fragile": false, "detail.first_fit_violation": true}},
        {"match": {"event": "BOX.OPEN", "detail.reason": "no_fit"}, "min": 0}
      ],
      "counterexample": {
        "text": "товар a (2) открыл коробку 0, товар b (3) поместился бы в коробку 0 (2+3<=10), но его положили в новую коробку 1",
        "log": [
          {"event": "BOX.OPEN", "detail": {"box": 0, "limit": 10}},
          {"event": "BOX.PUT", "detail": {"box": 0, "item": "a", "weight": 2, "fragile": false, "box_total": 2, "limit": 10, "first_fit_violation": false}},
          {"event": "BOX.OPEN", "detail": {"box": 1, "reason": "no_fit", "limit": 10}},
          {"event": "BOX.PUT", "detail": {"box": 1, "item": "b", "weight": 3, "fragile": false, "box_total": 3, "limit": 10, "first_fit_violation": true}}
        ]
      }
    },
    {
      "id": "C3",
      "text": "Новая коробка открывается только когда обычный товар никуда не помещается",
      "check": "test",
      "why_check": "BOX.OPEN с detail.reason=no_fit содержит detail.item — товар, ради которого открыли коробку; проверяем, что для каждого такого открытия у того же товара нет BOX.PUT в ранее открытую коробку",
      "expect": [
        {"match": {"event": "BOX.OPEN", "detail.reason": "no_fit", "detail.item": {"exists": true}}, "min": 0},
        {"none": {"event": "BOX.PUT", "detail.after_open_no_fit": true}}
      ],
      "counterexample": {
        "text": "коробка 0 открыта, товар b влезает, но открыли коробку 1 и положили туда",
        "log": [
          {"event": "BOX.OPEN", "detail": {"box": 0, "limit": 10}},
          {"event": "BOX.PUT", "detail": {"box": 0, "item": "a", "weight": 2, "fragile": false, "box_total": 2, "limit": 10}},
          {"event": "BOX.OPEN", "detail": {"box": 1, "reason": "no_fit", "item": "b", "limit": 10}},
          {"event": "BOX.PUT", "detail": {"box": 1, "item": "b", "weight": 3, "fragile": false, "box_total": 3, "limit": 10, "after_open_no_fit": true}}
        ]
      }
    }
  ],
  "REQ-0003": [
    {
      "id": "C4",
      "text": "Хрупкий товар едет один: для него открывают новую коробку, и больше в неё ничего не кладут",
      "check": "test",
      "why_check": "BOX.PUT хрупкого товара содержит detail.box_total == его вес (ничего до него) и detail.box_is_fresh (коробка открыта этим товаром); после укладки хрупкого в коробку box ни одной BOX.PUT с тем же box быть не должно",
      "expect": [
        {"match": {"event": "BOX.PUT", "detail.fragile": true, "detail.box_is_fresh": true, "detail.box_total_eq_weight": true}, "min": 0},
        {"none": {"event": "BOX.PUT", "detail.after_fragile": true}},
        {"none": {"event": "BOX.PUT", "detail.fragile": true, "detail.box_is_fresh": false}}
      ],
      "counterexample": {
        "text": "хрупкий f положили в коробку 1, затем туда же положили обычный g",
        "log": [
          {"event": "BOX.OPEN", "detail": {"box": 1, "reason": "fragile", "item": "f", "limit": 10}},
          {"event": "BOX.PUT", "detail": {"box": 1, "item": "f", "weight": 5, "fragile": true, "box_total": 5, "limit": 10, "box_is_fresh": true, "box_total_eq_weight": true}},
          {"event": "BOX.PUT", "detail": {"box": 1, "item": "g", "weight": 2, "fragile": false, "box_total": 7, "limit": 10, "after_fragile": true}}
        ]
      }
    }
  ],
  "REQ-0004": [
    {
      "id": "C5",
      "text": "Товар тяжелее limit попадает в rejected и ни в какую коробку не кладётся, даже если хрупкий",
      "check": "test",
      "why_check": "для перегруженного товара есть ITEM.REJECT с detail.reason=over_limit, и для него нет ни BOX.PUT, ни BOX.OPEN",
      "expect": [
        {"match": {"event": "ITEM.REJECT", "detail.reason": "over_limit"}, "min": 0},
        {"none": {"event": "BOX.PUT", "detail.over_limit": true}},
        {"none": {"event": "BOX.OPEN", "detail.item_over_limit": true}}
      ],
      "counterexample": {
        "text": "хрупкий товар весом 12 при limit=10 открыли отдельной коробкой и положили",
        "log": [
          {"event": "BOX.OPEN", "detail": {"box": 0, "reason": "fragile", "item": "h", "item_over_limit": true, "limit": 10}},
          {"event": "BOX.PUT", "detail": {"box": 0, "item": "h", "weight": 12, "fragile": true, "box_total": 12, "limit": 10, "over_limit": true}}
        ]
      }
    }
  ],
  "REQ-0005": [
    {
      "id": "C6",
      "text": "Каждый товар оказывается ровно в одной коробке или в rejected",
      "check": "test",
      "why_check": "каждый товар из входа даёт ровно одну завершающую запись: либо BOX.PUT (detail.item), либо ITEM.REJECT (detail.item); проверяем отсутствие двойных укладок и пропусков (ITEM.SKIPPED без решения запрещён)",
      "expect": [
        {"match": {"event": "BOX.PUT", "detail.item": {"exists": true}}, "min": 0},
        {"match": {"event": "ITEM.REJECT", "detail.item": {"exists": true}}, "min": 0},
        {"none": {"event": "BOX.PUT", "detail.duplicate_item": true}},
        {"none": {"event": "ITEM.UNRESOLVED", "detail.item": {"exists": true}}}
      ],
      "counterexample": {
        "text": "товар a уложен дважды, товар c не учтён вовсе",
        "log": [
          {"event": "BOX.PUT", "detail": {"box": 0, "item": "a", "weight": 2, "fragile": false, "box_total": 2, "limit": 10, "duplicate_item": true}},
          {"event": "BOX.PUT", "detail": {"box": 0, "item": "a", "weight": 2, "fragile": false, "box_total": 4, "limit": 10, "duplicate_item": true}},
          {"event": "ITEM.UNRESOLVED", "detail": {"item": "c", "weight": 1}}
        ]
      }
    }
  ]
}
>>>

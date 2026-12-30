<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 823, "completion_tokens": 3042, "total_tokens": 3865, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 1223}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00164445, "allowance": 0.00164445, "tokens": {"input": 823, "output": 3042, "reasoning": 1223, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Ни одна коробка не превышает limit: после каждой укладки суммарный вес коробки не больше limit",
      "check": "test",
      "why_check": "каждая укладка пишется с box_load_after — весом коробки после укладки; нарушение видно как box_load_after > limit",
      "expect": [
        {"match": {"event": "ITEM.PLACED", "detail.box_load_after": {"gte": 0}}, "min": 1},
        {"none": {"event": "ITEM.PLACED", "detail.box_load_after": {"gt": 10}}}
      ],
      "counterexample": {
        "text": "в коробку с грузом 8 кг доложили товар 4 кг при limit 10 — стало 12",
        "log": [
          {"event": "BOX.OPENED", "detail": {"box_index": 0, "limit": 10}},
          {"event": "ITEM.PLACED", "detail": {"item_id": "a", "weight": 8, "box_index": 0, "box_load_after": 8, "placement": "new", "fragile": false}},
          {"event": "ITEM.PLACED", "detail": {"item_id": "b", "weight": 4, "box_index": 0, "box_load_after": 12, "placement": "existing", "fragile": false}}
        ]
      }
    }
  ],
  "REQ-0002": [
    {
      "id": "C2",
      "text": "Обычный товар кладётся в первую подходящую коробку: перед укладкой в существующую коробку все более ранние открытые коробки помечены как пропущенные по overweight, а не по had_room",
      "check": "test",
      "why_check": "алгоритм логирует BOX.SKIP для каждой коробки, которую товар обошёл; причина had_room означала бы, что подходящая коробка была пропущена зря",
      "expect": [
        {"match": {"event": "ITEM.PLACED", "detail.placement": {"in": ["existing", "new"]}}, "min": 1},
        {"none": {"event": "BOX.SKIP", "detail.reason": "had_room"}},
        {"none": {"event": "ITEM.PLACED", "detail.placement": "existing", "detail.skipped_fitting_box": true}}
      ],
      "counterexample": {
        "text": "товар b помещался в коробку 0 (осталось 3 кг, вес b 2 кг), но его положили в коробку 1",
        "log": [
          {"event": "BOX.OPENED", "detail": {"box_index": 0, "limit": 10}},
          {"event": "ITEM.PLACED", "detail": {"item_id": "a", "weight": 7, "box_index": 0, "box_load_after": 7, "placement": "new", "fragile": false}},
          {"event": "BOX.SKIP", "detail": {"box_index": 0, "item_id": "b", "reason": "had_room"}},
          {"event": "BOX.OPENED", "detail": {"box_index": 1, "limit": 10}},
          {"event": "ITEM.PLACED", "detail": {"item_id": "b", "weight": 2, "box_index": 1, "box_load_after": 2, "placement": "new", "fragile": false, "skipped_fitting_box": true}}
        ]
      }
    }
  ],
  "REQ-0003": [
    {
      "id": "C3",
      "text": "Хрупкий товар открывает новую коробку и больше ничего в неё не кладётся",
      "check": "test",
      "why_check": "укладка хрупкого пишется с placement=new; любая последующая укладка в коробку, где лежит хрупкий, видна как box_shared_with_fragile=true",
      "expect": [
        {"none": {"event": "ITEM.PLACED", "detail.fragile": true, "detail.placement": "existing"}},
        {"none": {"event": "ITEM.PLACED", "detail.box_shared_with_fragile": true}}
      ],
      "counterexample": {
        "text": "хрупкий товар f открыл коробку 1, но туда же доложили обычный товар b",
        "log": [
          {"event": "BOX.OPENED", "detail": {"box_index": 1, "limit": 10}},
          {"event": "ITEM.PLACED", "detail": {"item_id": "f", "weight": 3, "box_index": 1, "box_load_after": 3, "placement": "new", "fragile": true}},
          {"event": "ITEM.PLACED", "detail": {"item_id": "b", "weight": 2, "box_index": 1, "box_load_after": 5, "placement": "existing", "fragile": false, "box_shared_with_fragile": true}}
        ]
      }
    }
  ],
  "REQ-0004": [
    {
      "id": "C4",
      "text": "Товар тяжелее limit отклоняется с причиной too_heavy и никогда не укладывается в коробку",
      "check": "test",
      "why_check": "отклонение пишется как ITEM.REJECTED с reason=too_heavy; укладка перетяжелого товара видна как ITEM.PLACED с weight > limit",
      "expect": [
        {"match": {"event": "ITEM.REJECTED", "detail.reason": "too_heavy"}, "min": 1},
        {"none": {"event": "ITEM.PLACED", "detail.weight": {"gt": 10}}}
      ],
      "counterexample": {
        "text": "товар весом 12 кг при limit 10 положили в новую коробку вместо отклонения",
        "log": [
          {"event": "BOX.OPENED", "detail": {"box_index": 0, "limit": 10}},
          {"event": "ITEM.PLACED", "detail": {"item_id": "heavy", "weight": 12, "box_index": 0, "box_load_after": 12, "placement": "new", "fragile": false}}
        ]
      }
    }
  ],
  "REQ-0005": [
    {
      "id": "C5",
      "text": "Каждый товар учтён ровно один раз: в итоговой сводке число уложенных плюс отклонённых равно числу товаров",
      "check": "test",
      "why_check": "в конце пишется APP.SUMMARY с total (число товаров) и accounted (placed + rejected); расхождение означает потерянный или задвоенный товар",
      "expect": [
        {"match": {"event": "APP.SUMMARY", "detail.total": {"gte": 1}}, "min": 1},
        {"none": {"event": "APP.SUMMARY", "detail.accounted": {"ne": 3}}},
        {"none": {"event": "APP.SUMMARY", "detail.total": {"ne": 3}}}
      ],
      "counterexample": {
        "text": "товар c не попал ни в коробку, ни в rejected: уложено 1, отклонено 1, total 3",
        "log": [
          {"event": "BOX.OPENED", "detail": {"box_index": 0, "limit": 10}},
          {"event": "ITEM.PLACED", "detail": {"item_id": "a", "weight": 4, "box_index": 0, "box_load_after": 4, "placement": "new", "fragile": false}},
          {"event": "ITEM.REJECTED", "detail": {"item_id": "b", "weight": 15, "reason": "too_heavy"}},
          {"event": "APP.SUMMARY", "detail": {"total": 3, "placed": 1, "rejected": 1, "accounted": 2}}
        ]
      }
    }
  ]
}
>>>


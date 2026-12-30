<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 823, "completion_tokens": 2872, "total_tokens": 3695, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 819}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00155945, "allowance": 0.00155945, "tokens": {"input": 823, "output": 2872, "reasoning": 819, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Суммарный вес коробки не превышает limit: в логе нет размещения, после которого вес коробки больше limit",
      "check": "test",
      "why_check": "каждое размещение пишет detail.box_total — вес коробки после укладки; нарушение видно как box_total > limit",
      "expect": [
        {"match": {"event": "APP.ITEM.PLACED", "detail.box_total": {"lte": {"detail": "limit"}}}, "min": 1},
        {"none": {"event": "APP.ITEM.PLACED", "detail.box_total": {"gt": {"detail": "limit"}}}}
      ],
      "counterexample": {
        "text": "в коробку с limit=10 положили товар 4 кг, когда там уже было 8 кг: box_total стал 12",
        "log": [
          {"event": "APP.BOX.OPEN", "detail": {"box": 1, "limit": 10}},
          {"event": "APP.ITEM.PLACED", "detail": {"item": "a", "box": 1, "weight": 8, "box_total": 8, "limit": 10}},
          {"event": "APP.ITEM.PLACED", "detail": {"item": "b", "box": 1, "weight": 4, "box_total": 12, "limit": 10}}
        ]
      }
    }
  ],
  "REQ-0002": [
    {
      "id": "C2",
      "text": "Обычный товар попадает в первую подходящую коробку: он не отклоняется, если в какой-то уже открытой коробке есть место",
      "check": "test",
      "why_check": "размещение обычного товара видно как APP.ITEM.PLACED с fragile=false; отклонение помещающегося товара видно как APP.ITEM.REJECTED с reason=no_space при weight <= limit",
      "expect": [
        {"match": {"event": "APP.ITEM.PLACED", "detail.fragile": false}, "min": 1},
        {"none": {"event": "APP.ITEM.REJECTED", "detail.reason": "no_space", "detail.weight": {"lte": {"detail": "limit"}}}}
      ],
      "counterexample": {
        "text": "обычный товар 4 кг при limit=10 отклонён, хотя место было",
        "log": [
          {"event": "APP.BOX.OPEN", "detail": {"box": 1, "limit": 10}},
          {"event": "APP.ITEM.REJECTED", "detail": {"item": "a", "weight": 4, "reason": "no_space", "limit": 10}}
        ]
      }
    },
    {
      "id": "C3",
      "text": "Обычный товар кладут в существующую коробку, если она помещает, а не открывают новую: нет открытия коробки, предшествующего укладке в непоследний бокс при наличии места",
      "check": "test",
      "why_check": "каждое размещение пишет detail.reused_box — признак, что коробка уже была открыта ранее; для обычного товара хотя бы часть укладок должна быть в переиспользованную коробку, а укладка в новую при наличии места в старой была бы видна как reused_box=false при box_total предыдущей коробки с запасом",
      "expect": [
        {"match": {"event": "APP.ITEM.PLACED", "detail.reused_box": true}, "min": 1},
        {"none": {"event": "APP.ITEM.PLACED", "detail.reused_box": false, "detail.earlier_box_had_room": true}}
      ],
      "counterexample": {
        "text": "в коробке 1 оставалось 6 кг места, но для товара 4 кг открыли коробку 2",
        "log": [
          {"event": "APP.BOX.OPEN", "detail": {"box": 1, "limit": 10}},
          {"event": "APP.ITEM.PLACED", "detail": {"item": "x", "box": 1, "weight": 4, "box_total": 4, "reused_box": false, "earlier_box_had_room": false}},
          {"event": "APP.BOX.OPEN", "detail": {"box": 2, "limit": 10}},
          {"event": "APP.ITEM.PLACED", "detail": {"item": "a", "box": 2, "weight": 4, "box_total": 4, "reused_box": false, "earlier_box_had_room": true}}
        ]
      }
    }
  ],
  "REQ-0003": [
    {
      "id": "C4",
      "text": "Хрупкий товар едет один: ни один товар не кладётся в коробку, где уже лежит хрупкий",
      "check": "test",
      "why_check": "каждая запись APP.ITEM.PLACED несёт detail.box_has_fragile — был ли хрупкий товар в этой коробке до укладки; укладка в коробку с хрупким видна как box_has_fragile=true",
      "expect": [
        {"match": {"event": "APP.ITEM.PLACED", "detail.fragile": true, "detail.box_has_fragile": false}, "min": 1},
        {"none": {"event": "APP.ITEM.PLACED", "detail.box_has_fragile": true}}
      ],
      "counterexample": {
        "text": "обычный товар доложили в коробку, где уже лежит хрупкий",
        "log": [
          {"event": "APP.BOX.OPEN", "detail": {"box": 1, "limit": 10}},
          {"event": "APP.ITEM.PLACED", "detail": {"item": "f", "box": 1, "weight": 2, "fragile": true, "box_total": 2, "box_has_fragile": false}},
          {"event": "APP.ITEM.PLACED", "detail": {"item": "a", "box": 1, "weight": 3, "fragile": false, "box_total": 5, "box_has_fragile": true}}
        ]
      }
    }
  ],
  "REQ-0004": [
    {
      "id": "C5",
      "text": "Товар тяжелее limit отклоняется и никуда не кладётся, даже если хрупкий",
      "check": "test",
      "why_check": "отклонение по весу видно как APP.ITEM.REJECTED с reason=too_heavy; укладка перетяжелого товара видна как APP.ITEM.PLACED с weight > limit",
      "expect": [
        {"match": {"event": "APP.ITEM.REJECTED", "detail.reason": "too_heavy", "detail.weight": {"gt": {"detail": "limit"}}}, "min": 1},
        {"none": {"event": "APP.ITEM.PLACED", "detail.weight": {"gt": {"detail": "limit"}}}}
      ],
      "counterexample": {
        "text": "хрупкий товар 12 кг при limit=10 положили в коробку вместо отклонения",
        "log": [
          {"event": "APP.BOX.OPEN", "detail": {"box": 1, "limit": 10}},
          {"event": "APP.ITEM.PLACED", "detail": {"item": "h", "box": 1, "weight": 12, "fragile": true, "box_total": 12, "limit": 10}}
        ]
      }
    }
  ],
  "REQ-0005": [
    {
      "id": "C6",
      "text": "Каждый товар учтён ровно один раз: ни один товар не появляется в двух коробках и не кладётся после отклонения",
      "check": "test",
      "why_check": "каждая запись APP.ITEM.PLACED и APP.ITEM.REJECTED несёт detail.item_seen_before — встречался ли этот id раньше в прогоне; двойной учёт виден как item_seen_before=true",
      "expect": [
        {"match": {"event": "APP.ITEM.SETTLED"}, "min": 1},
        {"none": {"event": "APP.ITEM.PLACED", "detail.item_seen_before": true}},
        {"none": {"event": "APP.ITEM.REJECTED", "detail.item_seen_before": true}}
      ],
      "counterexample": {
        "text": "товар 'a' положили в две коробки",
        "log": [
          {"event": "APP.BOX.OPEN", "detail": {"box": 1, "limit": 10}},
          {"event": "APP.ITEM.PLACED", "detail": {"item": "a", "box": 1, "weight": 4, "box_total": 4, "item_seen_before": false}},
          {"event": "APP.BOX.OPEN", "detail": {"box": 2, "limit": 10}},
          {"event": "APP.ITEM.PLACED", "detail": {"item": "a", "box": 2, "weight": 4, "box_total": 4, "item_seen_before": true}}
        ]
      }
    }
  ]
}
>>>


<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 823, "completion_tokens": 2524, "total_tokens": 3347, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 26}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00138545, "allowance": 0.00138545, "tokens": {"input": 823, "output": 2524, "reasoning": 26, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Суммарный вес каждой коробки не превышает limit",
      "check": "test",
      "why_check": "при укладке логируется вес коробки после добавления; условие проверяет, что ни одна запись о весе не превышает limit",
      "expect": [
        {"match": {"event": "BOX.WEIGHT"}, "min": 1},
        {"none": {"event": "BOX.WEIGHT", "detail.weight": {"gt": 10}}}
      ],
      "counterexample": {
        "text": "в коробку положили больше, чем limit: вес стал 14 при limit 10",
        "log": [
          {"event": "BOX.OPEN", "detail": {"box": 1}},
          {"event": "ITEM.PLACED", "detail": {"item": "a", "box": 1}},
          {"event": "BOX.WEIGHT", "detail": {"box": 1, "weight": 14, "limit": 10}}
        ]
      }
    },
    {
      "id": "C2",
      "text": "Коробка с весом ровно limit допустима (граничный случай не отклоняется)",
      "check": "test",
      "why_check": "тест укладывает товары суммарно ровно limit; лог показывает размещение без rejected",
      "expect": [
        {"match": {"event": "BOX.WEIGHT", "detail.weight": 10}, "min": 1},
        {"none": {"event": "ITEM.REJECTED", "detail.reason": "OVER_LIMIT"}}
      ],
      "counterexample": {
        "text": "проверка использует строгое неравенство, и товар весом ровно limit отклонён",
        "log": [
          {"event": "BOX.OPEN", "detail": {"box": 1}},
          {"event": "ITEM.REJECTED", "detail": {"item": "a", "reason": "OVER_LIMIT"}},
          {"event": "BOX.WEIGHT", "detail": {"box": 1, "weight": 4, "limit": 10}}
        ]
      }
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "Обычный товар кладётся в первую существующую коробку, куда помещается, иначе открывается новая",
      "check": "test",
      "why_check": "лог фиксирует кандидатов-коробки, проверенные на помещаемость, и выбранную коробку; тест с двумя коробками проверяет, что выбирается первая подходящая, а не вторая",
      "expect": [
        {"match": {"event": "ITEM.PLACED", "detail.item": "b", "detail.box": {"gte": 1}}, "min": 1},
        {"none": {"event": "ITEM.PLACED", "detail.item": "b", "detail.box": {"gt": 2}}},
        {"none": {"event": "BOX.OPEN", "detail.reason": "SKIP_FITTING"}}
      ],
      "counterexample": {
        "text": "обычный товар положили во вторую коробку, хотя он помещался в первую",
        "log": [
          {"event": "BOX.OPEN", "detail": {"box": 1}},
          {"event": "ITEM.PLACED", "detail": {"item": "a", "box": 1}},
          {"event": "BOX.OPEN", "detail": {"box": 2}},
          {"event": "ITEM.PLACED", "detail": {"item": "b", "box": 2}},
          {"event": "BOX.WEIGHT", "detail": {"box": 1, "weight": 4, "limit": 10}},
          {"event": "BOX.WEIGHT", "detail": {"box": 2, "weight": 4, "limit": 10}}
        ]
      }
    },
    {
      "id": "C4",
      "text": "Если обычный товар никуда не помещается, открывается новая коробка с причиной NO_FIT",
      "check": "test",
      "why_check": "лог содержит событие открытия коробки с причиной NO_FIT непосредственно перед укладкой товара",
      "expect": [
        {"match": {"event": "BOX.OPEN", "detail.reason": "NO_FIT"}, "min": 1},
        {"match": {"event": "ITEM.PLACED", "detail.item": "c"}, "min": 1}
      ],
      "counterexample": {
        "text": "товар, не помещающийся ни в одну коробку, отклонён вместо открытия новой коробки",
        "log": [
          {"event": "BOX.OPEN", "detail": {"box": 1}},
          {"event": "ITEM.PLACED", "detail": {"item": "a", "box": 1}},
          {"event": "BOX.WEIGHT", "detail": {"box": 1, "weight": 9, "limit": 10}},
          {"event": "ITEM.REJECTED", "detail": {"item": "c", "reason": "OVER_LIMIT"}}
        ]
      }
    }
  ],
  "REQ-0003": [
    {
      "id": "C5",
      "text": "Хрупкий товар открывает новую коробку и едет один",
      "check": "test",
      "why_check": "лог фиксирует открытие коробки с причиной FRAGILE и укладку ровно одного товара в неё; проверяется, что после хрупкого товара в эту коробку ничего не добавлено",
      "expect": [
        {"match": {"event": "BOX.OPEN", "detail.reason": "FRAGILE"}, "min": 1},
        {"match": {"event": "ITEM.PLACED", "detail.fragile": true}, "min": 1},
        {"none": {"event": "ITEM.PLACED", "detail.box": {"in": [2]}, "detail.fragile": false}}
      ],
      "counterexample": {
        "text": "в коробку с хрупким товаром положили ещё обычный товар",
        "log": [
          {"event": "BOX.OPEN", "detail": {"box": 1}},
          {"event": "ITEM.PLACED", "detail": {"item": "a", "box": 1, "fragile": false}},
          {"event": "BOX.OPEN", "detail": {"box": 2, "reason": "FRAGILE"}},
          {"event": "ITEM.PLACED", "detail": {"item": "f", "box": 2, "fragile": true}},
          {"event": "ITEM.PLACED", "detail": {"item": "b", "box": 2, "fragile": false}},
          {"event": "BOX.WEIGHT", "detail": {"box": 2, "weight": 9, "limit": 10}}
        ]
      }
    }
  ],
  "REQ-0004": [
    {
      "id": "C6",
      "text": "Товар тяжелее limit попадает в rejected с причиной OVER_LIMIT",
      "check": "test",
      "why_check": "тест подаёт товар тяжелее limit; лог содержит событие отклонения с причиной OVER_LIMIT и не содержит его укладки",
      "expect": [
        {"match": {"event": "ITEM.REJECTED", "detail.item": "heavy", "detail.reason": "OVER_LIMIT"}, "min": 1},
        {"none": {"event": "ITEM.PLACED", "detail.item": "heavy"}}
      ],
      "counterexample": {
        "text": "перегруженный товар уложен в коробку вместо отклонения",
        "log": [
          {"event": "BOX.OPEN", "detail": {"box": 1, "reason": "NO_FIT"}},
          {"event": "ITEM.PLACED", "detail": {"item": "heavy", "box": 1}},
          {"event": "BOX.WEIGHT", "detail": {"box": 1, "weight": 12, "limit": 10}}
        ]
      }
    },
    {
      "id": "C7",
      "text": "Хрупкий тяжелее limit тоже отклоняется (fragile не отменяет проверку веса)",
      "check": "test",
      "why_check": "тест подаёт хрупкий товар тяжелее limit; лог показывает отклонение и отсутствие открытия отдельной коробки для него",
      "expect": [
        {"match": {"event": "ITEM.REJECTED", "detail.item": "heavyf", "detail.reason": "OVER_LIMIT"}, "min": 1},
        {"none": {"event": "BOX.OPEN", "detail.reason": "FRAGILE", "detail.for_item": "heavyf"}}
      ],
      "counterexample": {
        "text": "хрупкий перегруз открыл отдельную коробку и был уложен, несмотря на вес",
        "log": [
          {"event": "BOX.OPEN", "detail": {"box": 1, "reason": "FRAGILE", "for_item": "heavyf"}},
          {"event": "ITEM.PLACED", "detail": {"item": "heavyf", "box": 1, "fragile": true}},
          {"event": "BOX.WEIGHT", "detail": {"box": 1, "weight": 12, "limit": 10}}
        ]
      }
    }
  ],
  "REQ-0005": [
    {
      "id": "C8",
      "text": "Каждый товар фигурирует в логе ровно один раз: либо PLACED, либо REJECTED",
      "check": "test",
      "why_check": "тест прогоняет набор товаров и проверяет, что для каждого id есть ровно одно событие PLACED или REJECTED",
      "expect": [
        {"match": {"event": "ITEM.PLACED", "detail.item": {"in": ["a", "b", "f"]}}, "min": 3},
        {"match": {"event": "ITEM.REJECTED", "detail.item": "heavy"}, "min": 1},
        {"none": {"event": "ITEM.PLACED", "detail.item": "heavy"}},
        {"none": {"event": "ITEM.REJECTED", "detail.item": {"in": ["a", "b", "f"]}}}
      ],
      "counterexample": {
        "text": "товар b уложен дважды (оказался в двух коробках)",
        "log": [
          {"event": "BOX.OPEN", "detail": {"box": 1}},
          {"event": "ITEM.PLACED", "detail": {"item": "a", "box": 1}},
          {"event": "ITEM.PLACED", "detail": {"item": "b", "box": 1}},
          {"event": "BOX.OPEN", "detail": {"box": 2}},
          {"event": "ITEM.PLACED", "detail": {"item": "b", "box": 2}},
          {"event": "BOX.WEIGHT", "detail": {"box": 1, "weight": 8, "limit": 10}},
          {"event": "BOX.WEIGHT", "detail": {"box": 2, "weight": 4, "limit": 10}}
        ]
      }
    }
  ]
}
>>>

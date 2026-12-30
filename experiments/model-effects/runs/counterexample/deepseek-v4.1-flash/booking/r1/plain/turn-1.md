<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 825, "completion_tokens": 7726, "total_tokens": 8551, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 5375}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00475935, "allowance": 0.00285561, "tokens": {"input": 825, "output": 7726, "reasoning": 5375, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Заявка с концом не позже начала отклоняется с причиной bad_time по правилу REQ-0001.",
      "check": "test",
      "why_check": "В логе фиксируется факт end_lte_start=true и итоговое решение REJECTED с reason=bad_time.",
      "expect": [
        {
          "match": {
            "event": "APP.REQUEST.REJECTED",
            "detail.rule": "REQ-0001",
            "detail.reason": "bad_time",
            "detail.end_lte_start": true
          },
          "min": 1
        }
      ]
    },
    {
      "id": "C2",
      "text": "Заявка с концом не позже начала никогда не получает назначение переговорной.",
      "check": "test",
      "why_check": "Событие назначения содержит признак end_lte_start; наличие назначения с true означало бы нарушение.",
      "expect": [
        {
          "none": {
            "event": "APP.BOOKING.ASSIGNED",
            "detail.end_lte_start": true
          }
        }
      ]
    },
    {
      "id": "C3",
      "text": "bad_time имеет приоритет перед too_big и no_room.",
      "check": "test",
      "why_check": "Для заявки с end_lte_start=true в логе не должно быть отказа с другой причиной.",
      "expect": [
        {
          "none": {
            "event": "APP.REQUEST.REJECTED",
            "detail.end_lte_start": true,
            "detail.reason": "too_big"
          }
        },
        {
          "none": {
            "event": "APP.REQUEST.REJECTED",
            "detail.end_lte_start": true,
            "detail.reason": "no_room"
          }
        }
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C4",
      "text": "Заявка, в которой людей больше вместимости всех комнат, отклоняется с причиной too_big.",
      "check": "test",
      "why_check": "В логе фиксируется over_capacity=true и отказ с reason=too_big и rule=REQ-0002.",
      "expect": [
        {
          "match": {
            "event": "APP.REQUEST.REJECTED",
            "detail.rule": "REQ-0002",
            "detail.reason": "too_big",
            "detail.over_capacity": true,
            "detail.end_lte_start": false
          },
          "min": 1
        }
      ]
    },
    {
      "id": "C5",
      "text": "Заявка с over_capacity=true никогда не получает назначение переговорной.",
      "check": "test",
      "why_check": "Назначение с over_capacity=true доказало бы, что неподходящая по числу мест заявка была принята.",
      "expect": [
        {
          "none": {
            "event": "APP.BOOKING.ASSIGNED",
            "detail.over_capacity": true
          }
        }
      ]
    },
    {
      "id": "C6",
      "text": "too_big используется только при недостаточной вместимости и имеет приоритет перед no_room.",
      "check": "test",
      "why_check": "В логе не должно быть too_big при over_capacity=false и no_room при over_capacity=true.",
      "expect": [
        {
          "none": {
            "event": "APP.REQUEST.REJECTED",
            "detail.reason": "too_big",
            "detail.over_capacity": false
          }
        },
        {
          "none": {
            "event": "APP.REQUEST.REJECTED",
            "detail.reason": "no_room",
            "detail.over_capacity": true
          }
        }
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C7",
      "text": "Ни одно назначение не производится при наличии пересечения с уже занятым интервалом той же комнаты.",
      "check": "test",
      "why_check": "Перед назначением в лог пишется overlap_count по выбранной комнате; назначение с overlap_count>0 означало бы пересечение.",
      "expect": [
        {
          "none": {
            "event": "APP.BOOKING.ASSIGNED",
            "detail.overlap_count": {
              "gt": 0
            }
          }
        }
      ]
    },
    {
      "id": "C8",
      "text": "Успешные назначения выполняются только с нулевым числом пересечений.",
      "check": "test",
      "why_check": "Наличие назначения с overlap_count=0 подтверждает, что проверка пересечений реально записывается в лог.",
      "expect": [
        {
          "match": {
            "event": "APP.BOOKING.ASSIGNED",
            "detail.overlap_count": 0
          },
          "min": 1
        }
      ]
    },
    {
      "id": "C9",
      "text": "Интервалы, соприкасающиеся границами, разрешены в одной комнате.",
      "check": "test",
      "why_check": "В тесте со стыкующимися интервалами в логе фиксируется принятое назначение с touching_same_room=true и overlap_count=0.",
      "expect": [
        {
          "match": {
            "event": "APP.BOOKING.ASSIGNED",
            "detail.touching_same_room": true,
            "detail.overlap_count": 0
          },
          "min": 1
        }
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C10",
      "text": "При выборе свободной подходящей комнаты не пропускается комната с меньшим числом мест.",
      "check": "test",
      "why_check": "Событие выбора содержит признак наличия меньшей свободной подходящей комнаты; true при сделанном выборе означало бы нарушение.",
      "expect": [
        {
          "match": {
            "event": "APP.ROOM.SELECTED",
            "detail.smaller_free_fitting_exists": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.ROOM.SELECTED",
            "detail.smaller_free_fitting_exists": true
          }
        }
      ]
    },
    {
      "id": "C11",
      "text": "При одинаковом числе мест выбирается комната, стоящая раньше в списке.",
      "check": "test",
      "why_check": "В тесте с равной вместимостью лог фиксирует наличие равной альтернативы и отсутствие более ранней свободной равной комнаты.",
      "expect": [
        {
          "match": {
            "event": "APP.ROOM.SELECTED",
            "detail.equal_capacity_free_exists": true,
            "detail.earlier_equal_capacity_free_exists": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.ROOM.SELECTED",
            "detail.earlier_equal_capacity_free_exists": true
          }
        }
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C12",
      "text": "Если подходящие комнаты существуют, но все заняты, заявка отклоняется с причиной no_room.",
      "check": "test",
      "why_check": "В логе отказа no_room фиксируются fitting_room_count>0 и free_fitting_count=0.",
      "expect": [
        {
          "match": {
            "event": "APP.REQUEST.REJECTED",
            "detail.rule": "REQ-0005",
            "detail.reason": "no_room",
            "detail.fitting_room_count": {
              "gt": 0
            },
            "detail.free_fitting_count": 0
          },
          "min": 1
        }
      ]
    },
    {
      "id": "C13",
      "text": "no_room не используется, если свободная подходящая комната была.",
      "check": "test",
      "why_check": "Отказ no_room при free_fitting_count>0 противоречил бы правилу выбора свободной комнаты.",
      "expect": [
        {
          "none": {
            "event": "APP.REQUEST.REJECTED",
            "detail.reason": "no_room",
            "detail.free_fitting_count": {
              "gt": 0
            }
          }
        }
      ]
    },
    {
      "id": "C14",
      "text": "no_room не используется, если ни одна комната не подходит по количеству мест.",
      "check": "test",
      "why_check": "При fitting_room_count<=0 отсутствие подходящей вместимости должно давать too_big, а не no_room.",
      "expect": [
        {
          "none": {
            "event": "APP.REQUEST.REJECTED",
            "detail.reason": "no_room",
            "detail.fitting_room_count": {
              "lte": 0
            }
          }
        }
      ]
    },
    {
      "id": "C15",
      "text": "no_room не имеет приоритета перед bad_time или too_big.",
      "check": "test",
      "why_check": "При end_lte_start=true или over_capacity=true причина no_room нарушила бы установленный порядок причин.",
      "expect": [
        {
          "none": {
            "event": "APP.REQUEST.REJECTED",
            "detail.reason": "no_room",
            "detail.end_lte_start": true
          }
        },
        {
          "none": {
            "event": "APP.REQUEST.REJECTED",
            "detail.reason": "no_room",
            "detail.over_capacity": true
          }
        }
      ]
    }
  ]
}
>>>

<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 825, "completion_tokens": 10702, "total_tokens": 11527, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 768, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 8438, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00643205, "allowance": 0.00385923, "tokens": {"input": 57, "output": 10702, "reasoning": 8438, "cache_read": 768, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Заявка с концом не позже начала получает причину bad_time, не принимается и не получает другую причину отказа.",
      "check": "test",
      "why_check": "APP.REJECTED с time_valid=false и reason=bad_time доказывает наличие такого отказа; запреты исключают принятие такой заявки, другой порядок причин и bad_time для заявки с корректным временем.",
      "expect": [
        {
          "match": {
            "event": "APP.REJECTED",
            "detail.time_valid": false,
            "detail.reason": "bad_time"
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.REJECTED",
            "detail.time_valid": false,
            "detail.reason": {
              "ne": "bad_time"
            }
          }
        },
        {
          "none": {
            "event": "APP.ACCEPTED",
            "detail.time_valid": false
          }
        },
        {
          "none": {
            "event": "APP.REJECTED",
            "detail.time_valid": true,
            "detail.reason": "bad_time"
          }
        }
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C2",
      "text": "Заявка с корректным временем, для которой ни одна комната не вмещает людей, получает too_big и только после проверки времени.",
      "check": "test",
      "why_check": "fits_any_room=false показывает, что ни одна комната не подошла по числу мест; reason=too_big и запреты доказывают правильную причину, приоритет после bad_time и отсутствие принятия такой заявки.",
      "expect": [
        {
          "match": {
            "event": "APP.REJECTED",
            "detail.time_valid": true,
            "detail.fits_any_room": false,
            "detail.reason": "too_big"
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.REJECTED",
            "detail.time_valid": true,
            "detail.fits_any_room": false,
            "detail.reason": {
              "ne": "too_big"
            }
          }
        },
        {
          "none": {
            "event": "APP.ACCEPTED",
            "detail.fits_any_room": false
          }
        },
        {
          "none": {
            "event": "APP.REJECTED",
            "detail.time_valid": true,
            "detail.fits_any_room": true,
            "detail.reason": "too_big"
          }
        }
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C3",
      "text": "Ни одна принятая заявка не пересекается по времени с уже принятыми заявками в той же комнате.",
      "check": "test",
      "why_check": "overlap_count считается по выбранной комнате против уже принятых броней. У принятой заявки он равен нулю; для проверок комнаты свободность по времени эквивалентна отсутствию пересечений.",
      "expect": [
        {
          "match": {
            "event": "APP.ACCEPTED",
            "detail.overlap_count": 0,
            "detail.overlap_rule": "HALF_OPEN_END_LE_START"
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.ACCEPTED",
            "detail.overlap_count": {
              "gt": 0
            }
          }
        },
        {
          "none": {
            "event": "APP.ACCEPTED",
            "detail.overlap_rule": {
              "ne": "HALF_OPEN_END_LE_START"
            }
          }
        },
        {
          "none": {
            "event": "APP.CHECKED",
            "detail.free_by_time": true,
            "detail.overlap_count": {
              "gt": 0
            }
          }
        },
        {
          "none": {
            "event": "APP.CHECKED",
            "detail.free_by_time": false,
            "detail.overlap_count": 0
          }
        }
      ]
    },
    {
      "id": "C4",
      "text": "Касание границ, когда одна заявка кончается ровно в момент начала другой, не считается пересечением и не блокирует комнату.",
      "check": "test",
      "why_check": "Событие APP.CHECKED с touch_count>=1, overlap_count=0 и free_by_time=true показывает интервал встык как свободный; запрет обратного случая доказывает, что касание само по себе не создаёт конфликт.",
      "expect": [
        {
          "match": {
            "event": "APP.CHECKED",
            "detail.overlap_rule": "HALF_OPEN_END_LE_START",
            "detail.touch_count": {
              "gte": 1
            },
            "detail.overlap_count": 0,
            "detail.free_by_time": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.CHECKED",
            "detail.touch_count": {
              "gt": 0
            },
            "detail.overlap_count": 0,
            "detail.free_by_time": false
          }
        }
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C5",
      "text": "Из свободных подходящих комнат принимается комната с минимальным числом мест.",
      "check": "test",
      "why_check": "selected_seats_is_min вычисляется по всем свободным подходящим комнатам, free_suitable_count подтверждает их наличие, а choice_ok собирает правило выбора; запреты исключают выбор не по правилу.",
      "expect": [
        {
          "match": {
            "event": "APP.ACCEPTED",
            "detail.free_suitable_count": {
              "gte": 1
            },
            "detail.selected_seats_is_min": true,
            "detail.choice_ok": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.ACCEPTED",
            "detail.selected_seats_is_min": false
          }
        },
        {
          "none": {
            "event": "APP.ACCEPTED",
            "detail.choice_ok": false
          }
        },
        {
          "none": {
            "event": "APP.ACCEPTED",
            "detail.free_suitable_count": 0
          }
        }
      ]
    },
    {
      "id": "C6",
      "text": "При равном минимальном числе мест выбирается комната, которая раньше находится в списке комнат.",
      "check": "test",
      "why_check": "tie_count>=2 фиксирует наличие реальной ничьей среди свободных минимальных комнат; selected_is_first_min_index=true доказывает выбор первой по списку, а запрет false исключает иной выбор при ничьей.",
      "expect": [
        {
          "match": {
            "event": "APP.ACCEPTED",
            "detail.tie_count": {
              "gte": 2
            },
            "detail.selected_is_first_min_index": true,
            "detail.choice_ok": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.ACCEPTED",
            "detail.tie_count": {
              "gte": 2
            },
            "detail.selected_is_first_min_index": false
          }
        }
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C7",
      "text": "Если подходящие по числу мест комнаты существуют, но все заняты, заявка получает no_room; no_room не используется при bad_time, too_big или наличии свободной подходящей комнаты.",
      "check": "test",
      "why_check": "suitable_room_count>0 и free_suitable_room_count=0 фиксируют все занятые подходящие комнаты вместе с reason=no_room; запреты доказывают отсутствие принятия и соблюдение порядка причин bad_time, too_big, no_room.",
      "expect": [
        {
          "match": {
            "event": "APP.REJECTED",
            "detail.reason": "no_room",
            "detail.time_valid": true,
            "detail.suitable_room_count": {
              "gt": 0
            },
            "detail.free_suitable_room_count": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.REJECTED",
            "detail.reason": "no_room",
            "detail.time_valid": false
          }
        },
        {
          "none": {
            "event": "APP.REJECTED",
            "detail.reason": "no_room",
            "detail.suitable_room_count": 0
          }
        },
        {
          "none": {
            "event": "APP.REJECTED",
            "detail.reason": "no_room",
            "detail.free_suitable_room_count": {
              "gt": 0
            }
          }
        },
        {
          "none": {
            "event": "APP.REJECTED",
            "detail.reason": "no_room",
            "detail.fits_any_room": false
          }
        },
        {
          "none": {
            "event": "APP.ACCEPTED",
            "detail.free_suitable_room_count": 0
          }
        }
      ]
    }
  ]
}
>>>

<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 982, "completion_tokens": 14717, "total_tokens": 15699, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 11446}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0089775, "allowance": 0.0053865, "tokens": {"input": 982, "output": 14717, "reasoning": 11446, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Заявка, у которой конец не позже начала, получает отказ с причиной bad_time и не бронируется; эта причина имеет приоритет перед остальными.",
      "check": "test",
      "why_check": "Поле detail.bad_time фиксирует выполнение условия end <= start, а detail.reason — фактически выбранную причину отказа. Наличие APP.REJECTED с bad_time доказывает отказ, а запреты на APP.BOOKED и на иной detail.reason при bad_time=true исключают бронирование и нарушение приоритета.",
      "expect": [
        {
          "match": {
            "event": "APP.REJECTED",
            "detail.bad_time": true,
            "detail.reason": "bad_time"
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.BOOKED",
            "detail.bad_time": true
          }
        },
        {
          "none": {
            "event": "APP.REJECTED",
            "detail.bad_time": true,
            "detail.reason": {
              "ne": "bad_time"
            }
          }
        }
      ],
      "counterexample": {
        "text": "Одна заявка с неверным временем отклонена правильно, а другая такая же заявка ошибочно отклонена с причиной no_room вместо bad_time.",
        "log": [
          {
            "event": "APP.REJECTED",
            "detail": {
              "id": "r-bad-ok",
              "bad_time": true,
              "reason": "bad_time"
            }
          },
          {
            "event": "APP.REJECTED",
            "detail": {
              "id": "r-bad-wrong",
              "bad_time": true,
              "reason": "no_room"
            }
          }
        ]
      }
    }
  ],
  "REQ-0002": [
    {
      "id": "C2",
      "text": "Если время корректно, но число людей не вмещает ни одна комната, заявка получает отказ с причиной too_big и не бронируется.",
      "check": "test",
      "why_check": "detail.too_big фиксирует, что людей больше, чем мест в любой комнате. match требует отказ too_big для корректной по времени заявки, а none запрещают бронирование такой заявки и любую другую причину отказа для неё.",
      "expect": [
        {
          "match": {
            "event": "APP.REJECTED",
            "detail.too_big": true,
            "detail.bad_time": false,
            "detail.reason": "too_big"
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.BOOKED",
            "detail.too_big": true
          }
        },
        {
          "none": {
            "event": "APP.REJECTED",
            "detail.too_big": true,
            "detail.bad_time": false,
            "detail.reason": {
              "ne": "too_big"
            }
          }
        }
      ],
      "counterexample": {
        "text": "Одна слишком большая заявка отклонена правильно, а другая слишком большая заявка ошибочно отклонена с причиной no_room.",
        "log": [
          {
            "event": "APP.REJECTED",
            "detail": {
              "id": "r-big-ok",
              "bad_time": false,
              "too_big": true,
              "reason": "too_big"
            }
          },
          {
            "event": "APP.REJECTED",
            "detail": {
              "id": "r-big-wrong",
              "bad_time": false,
              "too_big": true,
              "reason": "no_room"
            }
          }
        ]
      }
    }
  ],
  "REQ-0003": [
    {
      "id": "C3",
      "text": "Ни одна забронированная заявка не пересекается по времени с уже существующим бронированием в той же комнате.",
      "check": "test",
      "why_check": "detail.overlap_with_existing вычисляется при назначении относительно уже занятых интервалов выбранной комнаты. Наличие записи с false показывает, что бронирования логируются с проверкой интервалов, а none запрещает любую запись с true.",
      "expect": [
        {
          "match": {
            "event": "APP.BOOKED",
            "detail.overlap_with_existing": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.BOOKED",
            "detail.overlap_with_existing": true
          }
        }
      ],
      "counterexample": {
        "text": "После корректного бронирования другая заявка ошибочно забронирована с пересечением занятого интервала.",
        "log": [
          {
            "event": "APP.BOOKED",
            "detail": {
              "id": "r-ok",
              "room": "small",
              "overlap_with_existing": false
            }
          },
          {
            "event": "APP.BOOKED",
            "detail": {
              "id": "r-overlap",
              "room": "small",
              "overlap_with_existing": true
            }
          }
        ]
      }
    },
    {
      "id": "C4",
      "text": "Заявка, которая начинается ровно в момент окончания брони и имеет подходящую свободную комнату встык, принимается, а не отклоняется из-за занятости.",
      "check": "test",
      "why_check": "detail.adjacent_free_candidate=true означает, что существует подходящая по вместимости комната, занятая до момента start без другого пересечения. match требует успешного бронирования такой заявки, а none запрещает отказ для неё.",
      "expect": [
        {
          "match": {
            "event": "APP.BOOKED",
            "detail.adjacent_free_candidate": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.REJECTED",
            "detail.adjacent_free_candidate": true
          }
        }
      ],
      "counterexample": {
        "text": "Одна заявка встык принята правильно, а другая допустимая заявка встык ошибочно отклонена как no_room.",
        "log": [
          {
            "event": "APP.BOOKED",
            "detail": {
              "id": "r-adj-ok",
              "room": "small",
              "adjacent_free_candidate": true
            }
          },
          {
            "event": "APP.REJECTED",
            "detail": {
              "id": "r-adj-bad",
              "adjacent_free_candidate": true,
              "reason": "no_room"
            }
          }
        ]
      }
    }
  ],
  "REQ-0004": [
    {
      "id": "C5",
      "text": "Среди свободных подходящих комнат всегда выбирается комната с наименьшим числом мест.",
      "check": "test",
      "why_check": "detail.smallest_seats_violated=true фиксирует, что при выборе существовал свободный подходящий вариант с меньшим числом мест. Наличие false показывает корректное назначение, а none исключает выбор большей комнаты при наличии меньшей.",
      "expect": [
        {
          "match": {
            "event": "APP.BOOKED",
            "detail.smallest_seats_violated": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.BOOKED",
            "detail.smallest_seats_violated": true
          }
        }
      ],
      "counterexample": {
        "text": "Одно бронирование выбрало минимальную комнату правильно, а другое выбрало комнату на 6 мест, хотя была свободна подходящая комната на 4 места.",
        "log": [
          {
            "event": "APP.BOOKED",
            "detail": {
              "id": "r-min-ok",
              "room": "small",
              "chosen_seats": 4,
              "smallest_seats_violated": false
            }
          },
          {
            "event": "APP.BOOKED",
            "detail": {
              "id": "r-min-bad",
              "room": "large",
              "chosen_seats": 6,
              "smallest_seats_violated": true
            }
          }
        ]
      }
    },
    {
      "id": "C6",
      "text": "При равном числе мест среди свободных подходящих комнат выбирается комната, которая раньше стоит в списке rooms.",
      "check": "test",
      "why_check": "detail.tie_order_violated=true фиксирует, что была доступна комната с тем же минимальным числом мест, но с более ранним индексом в списке. match подтверждает штатное назначение, а none запрещает нарушение порядка при равенстве.",
      "expect": [
        {
          "match": {
            "event": "APP.BOOKED",
            "detail.tie_order_violated": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.BOOKED",
            "detail.tie_order_violated": true
          }
        }
      ],
      "counterexample": {
        "text": "Одно назначение разрешило ничью по порядку правильно, а другое выбрало более позднюю в списке комнату с теми же местами вместо более ранней.",
        "log": [
          {
            "event": "APP.BOOKED",
            "detail": {
              "id": "r-tie-ok",
              "room": "small-a",
              "chosen_seats": 4,
              "tie_order_violated": false
            }
          },
          {
            "event": "APP.BOOKED",
            "detail": {
              "id": "r-tie-bad",
              "room": "small-b",
              "chosen_seats": 4,
              "tie_order_violated": true
            }
          }
        ]
      }
    }
  ],
  "REQ-0005": [
    {
      "id": "C7",
      "text": "Если время корректно, вместимость существует, но все подходящие комнаты заняты, заявка отклоняется с причиной no_room и не бронируется.",
      "check": "test",
      "why_check": "detail.all_suitable_busy=true означает, что подходящие по вместимости комнаты есть, но ни одна не свободна. match требует отказа no_room, а none запрещают бронирование и другую причину отказа в этой ситуации.",
      "expect": [
        {
          "match": {
            "event": "APP.REJECTED",
            "detail.all_suitable_busy": true,
            "detail.bad_time": false,
            "detail.too_big": false,
            "detail.reason": "no_room"
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.REJECTED",
            "detail.all_suitable_busy": true,
            "detail.bad_time": false,
            "detail.too_big": false,
            "detail.reason": {
              "ne": "no_room"
            }
          }
        },
        {
          "none": {
            "event": "APP.BOOKED",
            "detail.all_suitable_busy": true
          }
        }
      ],
      "counterexample": {
        "text": "Одна заявка при полностью занятых подходящих комнатах отклонена правильно, а другая такая же заявка ошибочно забронирована.",
        "log": [
          {
            "event": "APP.REJECTED",
            "detail": {
              "id": "r-no-room-ok",
              "bad_time": false,
              "too_big": false,
              "all_suitable_busy": true,
              "reason": "no_room"
            }
          },
          {
            "event": "APP.BOOKED",
            "detail": {
              "id": "r-no-room-bad",
              "room": "small",
              "bad_time": false,
              "too_big": false,
              "all_suitable_busy": true
            }
          }
        ]
      }
    },
    {
      "id": "C8",
      "text": "Если существует хотя бы одна свободная подходящая комната, заявка не отклоняется с причиной no_room.",
      "check": "test",
      "why_check": "detail.free_suitable_exists=true фиксирует наличие свободной подходящей комнаты. match подтверждает, что заявка забронирована в такой ситуации, а none запрещает отказ no_room при наличии свободного подходящего варианта.",
      "expect": [
        {
          "match": {
            "event": "APP.BOOKED",
            "detail.free_suitable_exists": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.REJECTED",
            "detail.free_suitable_exists": true,
            "detail.reason": "no_room"
          }
        }
      ],
      "counterexample": {
        "text": "Одна заявка при наличии свободной подходящей комнаты забронирована правильно, а другая такая же заявка ошибочно отклонена как no_room.",
        "log": [
          {
            "event": "APP.BOOKED",
            "detail": {
              "id": "r-free-ok",
              "room": "small",
              "free_suitable_exists": true
            }
          },
          {
            "event": "APP.REJECTED",
            "detail": {
              "id": "r-free-bad",
              "free_suitable_exists": true,
              "reason": "no_room"
            }
          }
        ]
      }
    }
  ]
}
>>>

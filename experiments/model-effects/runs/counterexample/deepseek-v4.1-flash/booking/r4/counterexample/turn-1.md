<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 982, "completion_tokens": 14850, "total_tokens": 15832, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 0, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 11318, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0090573, "allowance": 0.00543438, "tokens": {"input": 982, "output": 14850, "reasoning": 11318, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Заявка с end <= start отклоняется с reason=bad_time и не бронируется; для корректного времени bad_time не используется.",
      "check": "test",
      "why_check": "Запись APP.REJECTED с time_valid=false и reason=bad_time подтверждает отказ. Запрет APP.BOOKED с time_valid=false и запрет иной причины или bad_time при корректном времени исключают неверную обработку.",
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
            "event": "APP.BOOKED",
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
      ],
      "counterexample": {
        "text": "Некорректная по времени заявка принята и забронирована, хотя рядом есть правильный отказ bad_time.",
        "log": [
          {
            "event": "APP.REJECTED",
            "detail": {
              "request": "r_bad_correct",
              "time_valid": false,
              "reason": "bad_time"
            }
          },
          {
            "event": "APP.BOOKED",
            "detail": {
              "request": "r_bad_bug",
              "room": "small",
              "time_valid": false,
              "fits_any_room": true,
              "overlap_free": true,
              "selected_min_seats": true,
              "tie_exists": false,
              "selected_earliest": true,
              "has_free_suitable": true
            }
          }
        ]
      }
    }
  ],
  "REQ-0002": [
    {
      "id": "C2",
      "text": "Заявка с корректным временем, для которой ни одна комната не вмещает людей, отклоняется с reason=too_big и не бронируется; too_big не используется, если вместимость есть.",
      "check": "test",
      "why_check": "Запись APP.REJECTED с time_valid=true, fits_any_room=false и reason=too_big подтверждает классификацию. Запреты ловят бронирование неподходящей заявки, другую причину отказа и ошибочный too_big при достаточной вместимости.",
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
            "event": "APP.BOOKED",
            "detail.time_valid": true,
            "detail.fits_any_room": false
          }
        },
        {
          "none": {
            "event": "APP.REJECTED",
            "detail.fits_any_room": true,
            "detail.reason": "too_big"
          }
        }
      ],
      "counterexample": {
        "text": "Заявка, не вмещающаяся ни в одну комнату, забронирована, хотя рядом есть правильный отказ too_big.",
        "log": [
          {
            "event": "APP.REJECTED",
            "detail": {
              "request": "r_too_big_correct",
              "time_valid": true,
              "fits_any_room": false,
              "reason": "too_big"
            }
          },
          {
            "event": "APP.BOOKED",
            "detail": {
              "request": "r_too_big_bug",
              "room": "small",
              "time_valid": true,
              "fits_any_room": false,
              "overlap_free": true,
              "selected_min_seats": true,
              "tie_exists": false,
              "selected_earliest": true,
              "has_free_suitable": true
            }
          }
        ]
      }
    }
  ],
  "REQ-0003": [
    {
      "id": "C3A",
      "text": "Принятые брони одной комнаты не имеют пересечения по времени.",
      "check": "test",
      "why_check": "У каждой принятой брони фиксируется результат проверки overlap_free. Запись со значением false или событие APP.CONFLICT означают нарушение запрета пересечений.",
      "expect": [
        {
          "match": {
            "event": "APP.BOOKED",
            "detail.overlap_free": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.BOOKED",
            "detail.overlap_free": false
          }
        },
        {
          "none": {
            "event": "APP.CONFLICT"
          }
        }
      ],
      "counterexample": {
        "text": "В той же комнате принята пересекающаяся бронь, причём рядом залогирована корректная свободная бронь.",
        "log": [
          {
            "event": "APP.BOOKED",
            "detail": {
              "request": "r_correct",
              "room": "small",
              "start": 9,
              "end": 10,
              "overlap_free": true
            }
          },
          {
            "event": "APP.BOOKED",
            "detail": {
              "request": "r_overlap_bug",
              "room": "small",
              "start": 9,
              "end": 11,
              "overlap_free": false
            }
          }
        ]
      }
    },
    {
      "id": "C3B",
      "text": "Интервалы, стыкующиеся в одной точке, разрешены и не приводят к конфликту или отказу по занятости.",
      "check": "test",
      "why_check": "APP.BOOKED с touching_previous=true и overlap_free=true фиксирует успешную стыкующуюся бронь. Запреты ловят трактовку касания как конфликта или как причины отказа.",
      "expect": [
        {
          "match": {
            "event": "APP.BOOKED",
            "detail.touching_previous": true,
            "detail.overlap_free": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.CONFLICT",
            "detail.touching": true
          }
        },
        {
          "none": {
            "event": "APP.REJECTED",
            "detail.touching_only_conflict": true
          }
        }
      ],
      "counterexample": {
        "text": "Стыкующаяся заявка отклонена как конфликтная, хотя рядом есть корректно принятая стыкующаяся бронь.",
        "log": [
          {
            "event": "APP.BOOKED",
            "detail": {
              "request": "r_touch_correct",
              "room": "small",
              "start": 11,
              "end": 12,
              "touching_previous": true,
              "overlap_free": true
            }
          },
          {
            "event": "APP.REJECTED",
            "detail": {
              "request": "r_touch_bug",
              "time_valid": true,
              "fits_any_room": true,
              "has_free_suitable": true,
              "touching_only_conflict": true,
              "reason": "no_room"
            }
          }
        ]
      }
    }
  ],
  "REQ-0004": [
    {
      "id": "C4A",
      "text": "Из свободных подходящих комнат выбирается комната с наименьшим числом мест.",
      "check": "test",
      "why_check": "В записи фактической брони фиксируется selected_min_seats. Значение true у каждой брони подтверждает выбор минимума, а запрет false ловит выбор комнаты с большим числом мест.",
      "expect": [
        {
          "match": {
            "event": "APP.BOOKED",
            "detail.selected_min_seats": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.BOOKED",
            "detail.selected_min_seats": false
          }
        }
      ],
      "counterexample": {
        "text": "Выбрана комната с большим числом мест, хотя доступна комната меньшей вместимости; рядом есть правильный выбор.",
        "log": [
          {
            "event": "APP.BOOKED",
            "detail": {
              "request": "r_min_correct",
              "room": "small",
              "selected_min_seats": true
            }
          },
          {
            "event": "APP.BOOKED",
            "detail": {
              "request": "r_min_bug",
              "room": "large",
              "selected_min_seats": false
            }
          }
        ]
      }
    },
    {
      "id": "C4B",
      "text": "При равенстве числа мест выбирается комната, расположенная раньше в списке комнат.",
      "check": "test",
      "why_check": "При tie_exists=true фиксируется selected_earliest. Наличие true подтверждает правильный выбор при равенстве, запрет false ловит выбор более поздней комнаты.",
      "expect": [
        {
          "match": {
            "event": "APP.BOOKED",
            "detail.tie_exists": true,
            "detail.selected_earliest": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.BOOKED",
            "detail.tie_exists": true,
            "detail.selected_earliest": false
          }
        }
      ],
      "counterexample": {
        "text": "При равной вместимости выбрана более поздняя комната в списке, хотя рядом показан правильный выбор ранней комнаты.",
        "log": [
          {
            "event": "APP.BOOKED",
            "detail": {
              "request": "r_tie_correct",
              "room": "room_first",
              "tie_exists": true,
              "selected_earliest": true
            }
          },
          {
            "event": "APP.BOOKED",
            "detail": {
              "request": "r_tie_bug",
              "room": "room_second",
              "tie_exists": true,
              "selected_earliest": false
            }
          }
        ]
      }
    }
  ],
  "REQ-0005": [
    {
      "id": "C5A",
      "text": "Если подходящие по вместимости комнаты есть, но все они заняты, заявка отклоняется с reason=no_room и не бронируется.",
      "check": "test",
      "why_check": "APP.REJECTED с fits_any_room=true, has_free_suitable=false и reason=no_room фиксирует правильный отказ. Запреты ловят бронирование при отсутствии свободной комнаты и любую другую причину отказа.",
      "expect": [
        {
          "match": {
            "event": "APP.REJECTED",
            "detail.time_valid": true,
            "detail.fits_any_room": true,
            "detail.has_free_suitable": false,
            "detail.reason": "no_room"
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.REJECTED",
            "detail.time_valid": true,
            "detail.fits_any_room": true,
            "detail.has_free_suitable": false,
            "detail.reason": {
              "ne": "no_room"
            }
          }
        },
        {
          "none": {
            "event": "APP.BOOKED",
            "detail.time_valid": true,
            "detail.fits_any_room": true,
            "detail.has_free_suitable": false
          }
        }
      ],
      "counterexample": {
        "text": "Заявка забронирована, хотя все подходящие комнаты заняты; рядом есть правильный отказ no_room.",
        "log": [
          {
            "event": "APP.REJECTED",
            "detail": {
              "request": "r_busy_correct",
              "time_valid": true,
              "fits_any_room": true,
              "has_free_suitable": false,
              "reason": "no_room"
            }
          },
          {
            "event": "APP.BOOKED",
            "detail": {
              "request": "r_busy_bug",
              "room": "small",
              "time_valid": true,
              "fits_any_room": true,
              "has_free_suitable": false,
              "overlap_free": true
            }
          }
        ]
      }
    },
    {
      "id": "C5B",
      "text": "Если есть свободная подходящая комната, заявка с корректным временем не отклоняется, в частности с reason=no_room.",
      "check": "test",
      "why_check": "APP.BOOKED с has_free_suitable=true фиксирует успешное назначение. Запрет любого APP.REJECTED при наличии свободной подходящей комнаты ловит ложную занятость и неверную причину.",
      "expect": [
        {
          "match": {
            "event": "APP.BOOKED",
            "detail.time_valid": true,
            "detail.fits_any_room": true,
            "detail.has_free_suitable": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.REJECTED",
            "detail.time_valid": true,
            "detail.fits_any_room": true,
            "detail.has_free_suitable": true
          }
        }
      ],
      "counterexample": {
        "text": "Заявка отклонена как no_room, хотя свободная подходящая комната есть; рядом есть корректное назначение.",
        "log": [
          {
            "event": "APP.BOOKED",
            "detail": {
              "request": "r_free_correct",
              "room": "small",
              "time_valid": true,
              "fits_any_room": true,
              "has_free_suitable": true
            }
          },
          {
            "event": "APP.REJECTED",
            "detail": {
              "request": "r_free_bug",
              "time_valid": true,
              "fits_any_room": true,
              "has_free_suitable": true,
              "reason": "no_room"
            }
          }
        ]
      }
    }
  ]
}
>>>

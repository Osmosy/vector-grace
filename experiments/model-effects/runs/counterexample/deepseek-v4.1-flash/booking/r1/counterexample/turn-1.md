<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 982, "completion_tokens": 15227, "total_tokens": 16209, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 0, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 11848, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0092835, "allowance": 0.0055701, "tokens": {"input": 982, "output": 15227, "reasoning": 11848, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Заявки с концом не позже начала имеют time_valid=false, отклоняются с reason=bad_time и room=null; среди них нет бронирований и отказов по другим причинам.",
      "check": "test",
      "why_check": "Поле time_valid фиксирует результат проверки end > start. Обязательное совпадение доказывает наличие bad_time-отказа, а none исключает принятие такой заявки, другой reason и ненулевую комнату.",
      "expect": [
        {
          "match": {
            "event": "APP.DECISION",
            "detail.time_valid": false,
            "detail.outcome": "rejected",
            "detail.reason": "bad_time",
            "detail.room": null
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.DECISION",
            "detail.time_valid": false,
            "detail.outcome": "booked"
          }
        },
        {
          "none": {
            "event": "APP.DECISION",
            "detail.time_valid": false,
            "detail.reason": {
              "ne": "bad_time"
            }
          }
        },
        {
          "none": {
            "event": "APP.DECISION",
            "detail.time_valid": false,
            "detail.reason": "bad_time",
            "detail.room": {
              "ne": null
            }
          }
        },
        {
          "none": {
            "event": "APP.DECISION",
            "detail.time_valid": false,
            "detail.room": {
              "exists": false
            }
          }
        },
        {
          "none": {
            "event": "APP.DECISION",
            "detail.time_valid": {
              "exists": false
            }
          }
        }
      ],
      "counterexample": {
        "text": "Одна bad_time-заявка отклонена правильно, но другая принята в комнату.",
        "log": [
          {
            "event": "APP.DECISION",
            "detail": {
              "request_id": "bad-ok",
              "time_valid": false,
              "outcome": "rejected",
              "reason": "bad_time",
              "room": null
            }
          },
          {
            "event": "APP.DECISION",
            "detail": {
              "request_id": "bad-bug",
              "time_valid": false,
              "outcome": "booked",
              "reason": null,
              "room": "small"
            }
          }
        ]
      }
    }
  ],
  "REQ-0002": [
    {
      "id": "C2",
      "text": "Заявка с корректным временем, не помещающаяся ни в одну комнату, отклоняется с reason=too_big и room=null; too_big не используется при вместимости или при неверном времени.",
      "check": "test",
      "why_check": "fits_any_room=false означает, что ни одна комната не вмещает число людей. Обязательное совпадение показывает отказ too_big, а none исключает бронирование, другой reason, ненулевую комнату и нарушение приоритета bad_time.",
      "expect": [
        {
          "match": {
            "event": "APP.DECISION",
            "detail.time_valid": true,
            "detail.fits_any_room": false,
            "detail.outcome": "rejected",
            "detail.reason": "too_big",
            "detail.room": null
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.DECISION",
            "detail.time_valid": true,
            "detail.fits_any_room": false,
            "detail.outcome": "booked"
          }
        },
        {
          "none": {
            "event": "APP.DECISION",
            "detail.time_valid": true,
            "detail.fits_any_room": false,
            "detail.reason": {
              "ne": "too_big"
            }
          }
        },
        {
          "none": {
            "event": "APP.DECISION",
            "detail.time_valid": true,
            "detail.fits_any_room": false,
            "detail.reason": "too_big",
            "detail.room": {
              "ne": null
            }
          }
        },
        {
          "none": {
            "event": "APP.DECISION",
            "detail.time_valid": false,
            "detail.reason": "too_big"
          }
        },
        {
          "none": {
            "event": "APP.DECISION",
            "detail.time_valid": true,
            "detail.fits_any_room": true,
            "detail.reason": "too_big"
          }
        },
        {
          "none": {
            "event": "APP.DECISION",
            "detail.fits_any_room": {
              "exists": false
            }
          }
        }
      ],
      "counterexample": {
        "text": "Одна слишком большая заявка отклонена correctly, но другая, тоже не помещающаяся, забронирована.",
        "log": [
          {
            "event": "APP.DECISION",
            "detail": {
              "request_id": "big-ok",
              "time_valid": true,
              "fits_any_room": false,
              "outcome": "rejected",
              "reason": "too_big",
              "room": null
            }
          },
          {
            "event": "APP.DECISION",
            "detail": {
              "request_id": "big-bug",
              "time_valid": true,
              "fits_any_room": false,
              "outcome": "booked",
              "reason": null,
              "room": "small"
            }
          }
        ]
      }
    }
  ],
  "REQ-0003": [
    {
      "id": "C3",
      "text": "Среди принятых заявок нет пересечений в одной комнате: overlap_count всегда 0; при этом встык заявка принята с touching_existing=true и overlap_count=0.",
      "check": "test",
      "why_check": "overlap_count фиксирует число уже занятых интервалов той же комнаты со строгим пересечением. none исключает любое пересечение, а обязательное touching_existing=true у принятой заявки при overlap_count=0 показывает, что равенство границ не считается пересечением.",
      "expect": [
        {
          "match": {
            "event": "APP.DECISION",
            "detail.outcome": "booked",
            "detail.overlap_count": 0
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.DECISION",
            "detail.outcome": "booked",
            "detail.touching_existing": true,
            "detail.overlap_count": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.DECISION",
            "detail.outcome": "booked",
            "detail.overlap_count": {
              "gt": 0
            }
          }
        },
        {
          "none": {
            "event": "APP.DECISION",
            "detail.outcome": "booked",
            "detail.overlap_count": {
              "exists": false
            }
          }
        },
        {
          "none": {
            "event": "APP.DECISION",
            "detail.outcome": "booked",
            "detail.touching_existing": {
              "exists": false
            }
          }
        }
      ],
      "counterexample": {
        "text": "Есть правильная встык-заявка, но другая принятая заявка пересекается с уже занятым интервалом.",
        "log": [
          {
            "event": "APP.DECISION",
            "detail": {
              "request_id": "touch-ok",
              "room": "small",
              "outcome": "booked",
              "overlap_count": 0,
              "touching_existing": true
            }
          },
          {
            "event": "APP.DECISION",
            "detail": {
              "request_id": "overlap-bug",
              "room": "small",
              "outcome": "booked",
              "overlap_count": 1,
              "touching_existing": false
            }
          }
        ]
      }
    }
  ],
  "REQ-0004": [
    {
      "id": "C4",
      "text": "При бронировании выбранная комната имеет candidate_rank=1 среди свободных подходящих комнат, упорядоченных по числу мест и затем по позиции в списке; для случая равных минимальных мест также виден выбор первой.",
      "check": "test",
      "why_check": "candidate_rank — место выбранной комнаты в отсортированном по (seats, исходный индекс) списке свободных подходящих комнат. Совпадения показывают обычный и ничейный выбор, а none исключает выбор не первого кандидата.",
      "expect": [
        {
          "match": {
            "event": "APP.DECISION",
            "detail.outcome": "booked",
            "detail.candidate_rank": 1
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.DECISION",
            "detail.outcome": "booked",
            "detail.candidate_rank": 1,
            "detail.best_tie_count": {
              "gte": 2
            }
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.DECISION",
            "detail.outcome": "booked",
            "detail.candidate_rank": {
              "ne": 1
            }
          }
        },
        {
          "none": {
            "event": "APP.DECISION",
            "detail.outcome": "booked",
            "detail.candidate_rank": {
              "exists": false
            }
          }
        },
        {
          "none": {
            "event": "APP.DECISION",
            "detail.outcome": "booked",
            "detail.best_tie_count": {
              "exists": false
            }
          }
        }
      ],
      "counterexample": {
        "text": "Один выбор сделан правильно из двух равных комнат, но другой раз выбрана вторая в порядке списка равная или худшая комната.",
        "log": [
          {
            "event": "APP.DECISION",
            "detail": {
              "request_id": "choice-ok",
              "room": "small-first",
              "outcome": "booked",
              "candidate_rank": 1,
              "best_tie_count": 2
            }
          },
          {
            "event": "APP.DECISION",
            "detail": {
              "request_id": "choice-bug",
              "room": "small-second",
              "outcome": "booked",
              "candidate_rank": 2,
              "best_tie_count": 2
            }
          }
        ]
      }
    }
  ],
  "REQ-0005": [
    {
      "id": "C5",
      "text": "Если подходящие комнаты существуют, но ни одна не свободна, заявка отклоняется с reason=no_room и room=null; no_room не используется при свободной подходящей комнате, отсутствии подходящих комнат или неверном времени.",
      "check": "test",
      "why_check": "suitable_total_count>0 фиксирует наличие подходящих по вместимости комнат, а suitable_free_count=0 — что все они заняты. Обязательное совпадение показывает требуемый отказ, а none исключает отказ при свободной комнате, подмену too_big/bad_time и бронирование при нуле свободных.",
      "expect": [
        {
          "match": {
            "event": "APP.DECISION",
            "detail.time_valid": true,
            "detail.suitable_total_count": {
              "gt": 0
            },
            "detail.suitable_free_count": 0,
            "detail.outcome": "rejected",
            "detail.reason": "no_room",
            "detail.room": null
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.DECISION",
            "detail.time_valid": true,
            "detail.suitable_total_count": 0,
            "detail.reason": "no_room"
          }
        },
        {
          "none": {
            "event": "APP.DECISION",
            "detail.time_valid": false,
            "detail.reason": "no_room"
          }
        },
        {
          "none": {
            "event": "APP.DECISION",
            "detail.time_valid": true,
            "detail.suitable_total_count": {
              "gt": 0
            },
            "detail.suitable_free_count": {
              "gt": 0
            },
            "detail.reason": "no_room"
          }
        },
        {
          "none": {
            "event": "APP.DECISION",
            "detail.time_valid": true,
            "detail.suitable_total_count": {
              "gt": 0
            },
            "detail.suitable_free_count": 0,
            "detail.outcome": "booked"
          }
        },
        {
          "none": {
            "event": "APP.DECISION",
            "detail.reason": "no_room",
            "detail.room": {
              "ne": null
            }
          }
        },
        {
          "none": {
            "event": "APP.DECISION",
            "detail.reason": "no_room",
            "detail.suitable_free_count": {
              "exists": false
            }
          }
        }
      ],
      "counterexample": {
        "text": "Один отказ no_room произошёл при полностью занятых подходящих комнатах, но рядом есть ошибочный no_room, когда подходящая комната свободна.",
        "log": [
          {
            "event": "APP.DECISION",
            "detail": {
              "request_id": "busy-ok",
              "time_valid": true,
              "suitable_total_count": 2,
              "suitable_free_count": 0,
              "outcome": "rejected",
              "reason": "no_room",
              "room": null
            }
          },
          {
            "event": "APP.DECISION",
            "detail": {
              "request_id": "busy-bug",
              "time_valid": true,
              "suitable_total_count": 2,
              "suitable_free_count": 1,
              "outcome": "rejected",
              "reason": "no_room",
              "room": null
            }
          }
        ]
      }
    }
  ]
}
>>>

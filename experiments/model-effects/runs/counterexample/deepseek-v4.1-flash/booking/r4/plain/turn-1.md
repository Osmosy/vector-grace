<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 825, "completion_tokens": 9426, "total_tokens": 10251, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 6940}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00577935, "allowance": 0.00346761, "tokens": {"input": 825, "output": 9426, "reasoning": 6940, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Заявки с концом раньше начала и с концом, равным началу, отклоняются с причиной bad_time и не получают комнату.",
      "check": "test",
      "why_check": "В логе должны присутствовать отказы APP.REJECTED для обоих видов нарушения интервала с reason=bad_time и rule=bad_time; при этом не должно быть ни одного назначения APP.ASSIGNED для заявки с time_valid=false.",
      "expect": [
        {
          "match": {
            "event": "APP.REJECTED",
            "detail.reason": "bad_time",
            "detail.rule": "bad_time",
            "detail.invalid_kind": "end_lt_start"
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.REJECTED",
            "detail.reason": "bad_time",
            "detail.rule": "bad_time",
            "detail.invalid_kind": "end_eq_start"
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.ASSIGNED",
            "detail.time_valid": false
          }
        }
      ]
    },
    {
      "id": "C2",
      "text": "При одновременном нарушении условия времени и превышении вместимости выбирается первая причина bad_time, а не too_big или no_room.",
      "check": "test",
      "why_check": "Сценарий с обоими нарушениями должен дать отказ с reason=bad_time и не должен дать отказ с reason=too_big, reason=no_room или назначение комнаты.",
      "expect": [
        {
          "match": {
            "event": "APP.REJECTED",
            "detail.case": "bad_time_over_too_big",
            "detail.reason": "bad_time"
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.REJECTED",
            "detail.case": "bad_time_over_too_big",
            "detail.reason": "too_big"
          }
        },
        {
          "none": {
            "event": "APP.REJECTED",
            "detail.case": "bad_time_over_too_big",
            "detail.reason": "no_room"
          }
        },
        {
          "none": {
            "event": "APP.ASSIGNED",
            "detail.case": "bad_time_over_too_big"
          }
        }
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "Заявка, для которой людей больше, чем мест в любой комнате, отклоняется с причиной too_big и не получает комнату.",
      "check": "test",
      "why_check": "В логе должен быть отказ APP.REJECTED с reason=too_big и rule=too_big при fits_capacity=false; ни одно назначение не должно иметь fits_capacity=false.",
      "expect": [
        {
          "match": {
            "event": "APP.REJECTED",
            "detail.reason": "too_big",
            "detail.rule": "too_big",
            "detail.fits_capacity": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.ASSIGNED",
            "detail.fits_capacity": false
          }
        }
      ]
    },
    {
      "id": "C4",
      "text": "Если заявка превышает вместимость всех комнат, причина too_big имеет приоритет над no_room.",
      "check": "test",
      "why_check": "Для сценария too_big_valid_time должен быть зафиксирован отказ too_big; отказ no_room и назначение комнаты в этом сценарии запрещены.",
      "expect": [
        {
          "match": {
            "event": "APP.REJECTED",
            "detail.case": "too_big_valid_time",
            "detail.reason": "too_big"
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.REJECTED",
            "detail.case": "too_big_valid_time",
            "detail.reason": "no_room"
          }
        },
        {
          "none": {
            "event": "APP.ASSIGNED",
            "detail.case": "too_big_valid_time"
          }
        }
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C5",
      "text": "Ни одна принятая заявка не пересекается по времени с другой заявкой в той же комнате.",
      "check": "test",
      "why_check": "Итоговый аудит расписаний по комнатам должен сообщить overlaps_found=0; также ни одно назначение не должно иметь overlap_count>0 и не должно быть аудита с положительным числом пересечений.",
      "expect": [
        {
          "match": {
            "event": "APP.AUDITED",
            "detail.scope": "per_room_schedule",
            "detail.overlaps_found": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.ASSIGNED",
            "detail.overlap_count": {
              "gt": 0
            }
          }
        },
        {
          "none": {
            "event": "APP.AUDITED",
            "detail.overlaps_found": {
              "gt": 0
            }
          }
        }
      ]
    },
    {
      "id": "C6",
      "text": "Заявка, начинающаяся ровно в момент окончания предыдущей заявки в той же комнате, считается допустимой и получает комнату.",
      "check": "test",
      "why_check": "В сценарии touching_boundary должно быть назначение с тем же помещением, нулевым зазором на границе и без пересечения; отказ по этому сценарию недопустим.",
      "expect": [
        {
          "match": {
            "event": "APP.ASSIGNED",
            "detail.case": "touching_boundary",
            "detail.same_room_as_previous": true,
            "detail.boundary_gap_hours": 0,
            "detail.overlap_count": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.REJECTED",
            "detail.case": "touching_boundary"
          }
        }
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C7",
      "text": "Среди свободных подходящих комнат выбирается комната с наименьшим числом мест.",
      "check": "test",
      "why_check": "В сценарии smallest_free_room должно быть назначение по политике min_seats_then_index при наличии более крупных свободных кандидатов, с нулевым превышением минимальной вместимости; назначений с лишними местами быть не должно.",
      "expect": [
        {
          "match": {
            "event": "APP.ASSIGNED",
            "detail.case": "smallest_free_room",
            "detail.selection_policy": "min_seats_then_index",
            "detail.chosen_is_smallest": true,
            "detail.larger_free_candidates": {
              "gt": 0
            },
            "detail.excess_seats_over_minimum": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.ASSIGNED",
            "detail.case": "smallest_free_room",
            "detail.excess_seats_over_minimum": {
              "gt": 0
            }
          }
        }
      ]
    },
    {
      "id": "C8",
      "text": "При одинаковом минимальном числе мест выбирается комната, которая раньше стоит в списке.",
      "check": "test",
      "why_check": "В сценарии seat_tie должно быть несколько равных минимальных кандидатов и назначение самой ранней из них: selected_earliest_tie=true и index_gap_from_earliest=0; выбор более поздней комнаты запрещён.",
      "expect": [
        {
          "match": {
            "event": "APP.ASSIGNED",
            "detail.case": "seat_tie",
            "detail.selection_policy": "min_seats_then_index",
            "detail.tie_count": {
              "gt": 1
            },
            "detail.selected_earliest_tie": true,
            "detail.index_gap_from_earliest": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.ASSIGNED",
            "detail.case": "seat_tie",
            "detail.selected_earliest_tie": false
          }
        },
        {
          "none": {
            "event": "APP.ASSIGNED",
            "detail.case": "seat_tie",
            "detail.index_gap_from_earliest": {
              "gt": 0
            }
          }
        }
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C9",
      "text": "Если подходящие по вместимости комнаты существуют, но все заняты на запрошенный интервал, заявка отклоняется с причиной no_room и не получает комнату.",
      "check": "test",
      "why_check": "В сценарии all_suitable_busy должен быть отказ APP.REJECTED с reason=no_room, при suitable_rooms_count>0 и free_suitable_rooms_count=0; назначение комнаты и более ранние причины bad_time или too_big для этого сценария недопустимы.",
      "expect": [
        {
          "match": {
            "event": "APP.REJECTED",
            "detail.case": "all_suitable_busy",
            "detail.reason": "no_room",
            "detail.suitable_rooms_count": {
              "gt": 0
            },
            "detail.free_suitable_rooms_count": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.ASSIGNED",
            "detail.case": "all_suitable_busy"
          }
        },
        {
          "none": {
            "event": "APP.REJECTED",
            "detail.case": "all_suitable_busy",
            "detail.reason": {
              "in": [
                "bad_time",
                "too_big"
              ]
            }
          }
        }
      ]
    }
  ]
}
>>>

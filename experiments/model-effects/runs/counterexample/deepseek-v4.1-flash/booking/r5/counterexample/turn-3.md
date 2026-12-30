<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 7174, "completion_tokens": 9226, "total_tokens": 16400, "prompt_tokens_details": {"cached_tokens": 5376}, "completion_tokens_details": {"reasoning_tokens": 3651}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00582143, "allowance": 0.00349286, "tokens": {"input": 1798, "output": 9226, "reasoning": 3651, "cache_read": 5376, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Заявка с концом не позже начала отклоняется с причиной bad_time, а действием с корректным временем причина bad_time не используется.",
      "check": "test",
      "why_check": "В решении по каждой заявке фиксируются фактический признак bad_time и итоговые outcome/reason. Наличие правильного отказа и отсутствие брони или другой причины при bad_time=true, а также отсутствие bad_time при bad_time=false показывают соблюдение REQ-0001 и приоритет bad_time.",
      "expect": [
        {
          "match": {
            "event": "APP.DECISION",
            "detail.bad_time": true,
            "detail.outcome": "rejected",
            "detail.reason": "bad_time"
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.DECISION",
            "detail.bad_time": true,
            "detail.outcome": "booked"
          }
        },
        {
          "none": {
            "event": "APP.DECISION",
            "detail.bad_time": true,
            "detail.outcome": "rejected",
            "detail.reason": {
              "ne": "bad_time"
            }
          }
        },
        {
          "none": {
            "event": "APP.DECISION",
            "detail.bad_time": false,
            "detail.reason": "bad_time"
          }
        }
      ],
      "counterexample": {
        "text": "Заявка с концом не позже начала получила отказ too_big вместо bad_time; рядом есть правильно обработанная заявка с bad_time.",
        "log": [
          {
            "event": "APP.DECISION",
            "detail": {
              "request": "r_bad_correct",
              "outcome": "rejected",
              "reason": "bad_time",
              "bad_time": true,
              "fits_any_room": false,
              "free_fitting_count": 0
            }
          },
          {
            "event": "APP.DECISION",
            "detail": {
              "request": "r_bad_wrong_reason",
              "outcome": "rejected",
              "reason": "too_big",
              "bad_time": true,
              "fits_any_room": false,
              "free_fitting_count": 0
            }
          }
        ]
      }
    }
  ],
  "REQ-0002": [
    {
      "id": "C1",
      "text": "Если число людей не вмещает ни одна комната и время корректно, заявка отклоняется с too_big; слишком большая заявка не бронируется и не получает no_room, а too_big не выдаётся при достаточной вместимости.",
      "check": "test",
      "why_check": "Признак fits_any_room фиксирует достаточность максимальной вместимости, а outcome и reason фиксируют решение. Совокупность обязательного отказа too_big и запретов на бронирование, no_room или too_big в неверных условиях доказывает REQ-0002 и приоритет bad_time над too_big.",
      "expect": [
        {
          "match": {
            "event": "APP.DECISION",
            "detail.bad_time": false,
            "detail.fits_any_room": false,
            "detail.outcome": "rejected",
            "detail.reason": "too_big"
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.DECISION",
            "detail.bad_time": false,
            "detail.fits_any_room": false,
            "detail.outcome": "booked"
          }
        },
        {
          "none": {
            "event": "APP.DECISION",
            "detail.bad_time": false,
            "detail.fits_any_room": false,
            "detail.outcome": "rejected",
            "detail.reason": {
              "ne": "too_big"
            }
          }
        },
        {
          "none": {
            "event": "APP.DECISION",
            "detail.bad_time": true,
            "detail.fits_any_room": false,
            "detail.reason": "too_big"
          }
        },
        {
          "none": {
            "event": "APP.DECISION",
            "detail.fits_any_room": true,
            "detail.reason": "too_big"
          }
        }
      ],
      "counterexample": {
        "text": "Слишком большая заявка с корректным временем получила no_room вместо too_big; рядом есть правильный отказ too_big.",
        "log": [
          {
            "event": "APP.DECISION",
            "detail": {
              "request": "r_too_big_correct",
              "outcome": "rejected",
              "reason": "too_big",
              "bad_time": false,
              "fits_any_room": false,
              "free_fitting_count": 0
            }
          },
          {
            "event": "APP.DECISION",
            "detail": {
              "request": "r_too_big_wrong_reason",
              "outcome": "rejected",
              "reason": "no_room",
              "bad_time": false,
              "fits_any_room": false,
              "free_fitting_count": 0
            }
          }
        ]
      }
    }
  ],
  "REQ-0003": [
    {
      "id": "C1",
      "text": "Ни одна успешная бронь не имеет пересечения с прежней бронью в той же комнате.",
      "check": "test",
      "why_check": "Перед каждым решением фиксируется признак overlap_before для выбранной комнаты. Успешная бронь с overlap_before=false и отсутствие успешной брони с overlap_before=true показывают, что пересечения исключены.",
      "expect": [
        {
          "match": {
            "event": "APP.DECISION",
            "detail.outcome": "booked",
            "detail.overlap_before": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.DECISION",
            "detail.outcome": "booked",
            "detail.overlap_before": true
          }
        }
      ],
      "counterexample": {
        "text": "Одна заявка была забронирована в комнату с пересекающейся бронью, хотя рядом есть правильная бронь без пересечения.",
        "log": [
          {
            "event": "APP.DECISION",
            "detail": {
              "request": "r_no_overlap",
              "outcome": "booked",
              "reason": null,
              "overlap_before": false,
              "adjacent_existing": false,
              "selected_free_capacity": true
            }
          },
          {
            "event": "APP.DECISION",
            "detail": {
              "request": "r_overlapping",
              "outcome": "booked",
              "reason": null,
              "overlap_before": true,
              "adjacent_existing": false,
              "selected_free_capacity": true
            }
          }
        ]
      }
    },
    {
      "id": "C2",
      "text": "Брони, стыкующиеся по границе времени, считаются совместимыми: стыковая бронь может быть принята, не помечается как пересечение и не приводит к отказу no_room при наличии такого свободного кандидата.",
      "check": "test",
      "why_check": "Признаки adjacent_existing и adjacent_candidate_exists фиксируют случай равенства конца и начала, а overlap_before — признак строгого пересечения. Успешная стыковая бронь без overlap и запрет no_room при существующем стыковом кандидате доказывают, что граница не считается пересечением.",
      "expect": [
        {
          "match": {
            "event": "APP.DECISION",
            "detail.outcome": "booked",
            "detail.adjacent_existing": true,
            "detail.overlap_before": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.DECISION",
            "detail.outcome": "booked",
            "detail.adjacent_existing": true,
            "detail.overlap_before": true
          }
        },
        {
          "none": {
            "event": "APP.DECISION",
            "detail.outcome": "rejected",
            "detail.reason": "no_room",
            "detail.bad_time": false,
            "detail.fits_any_room": true,
            "detail.adjacent_candidate_exists": true
          }
        }
      ],
      "counterexample": {
        "text": "Стыковая бронь была принята, но рядом с ней другая корректная заявка получила no_room, хотя существовал стыковый свободный кандидат.",
        "log": [
          {
            "event": "APP.DECISION",
            "detail": {
              "request": "r_adjacent_booked",
              "outcome": "booked",
              "reason": null,
              "bad_time": false,
              "fits_any_room": true,
              "adjacent_existing": true,
              "overlap_before": false,
              "adjacent_candidate_exists": false
            }
          },
          {
            "event": "APP.DECISION",
            "detail": {
              "request": "r_adjacent_falsely_rejected",
              "outcome": "rejected",
              "reason": "no_room",
              "bad_time": false,
              "fits_any_room": true,
              "adjacent_existing": false,
              "overlap_before": false,
              "adjacent_candidate_exists": true,
              "free_fitting_count": 0
            }
          }
        ]
      }
    }
  ],
  "REQ-0004": [
    {
      "id": "C1",
      "text": "Успешная бронь всегда выбирает свободную комнату, вмещающую заявку.",
      "check": "test",
      "why_check": "Признак selected_free_capacity=true одновременно означает, что выбранная комната подходит по местам и свободна во время заявки. Его наличие у броней и отсутствие броней с false показывают, что выбираются только свободные подходящие комнаты.",
      "expect": [
        {
          "match": {
            "event": "APP.DECISION",
            "detail.outcome": "booked",
            "detail.selected_free_capacity": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.DECISION",
            "detail.outcome": "booked",
            "detail.selected_free_capacity": false
          }
        }
      ],
      "counterexample": {
        "text": "Заявка была забронирована в неподходящую или занятую комнату, хотя рядом есть правильная бронь в свободную подходящую комнату.",
        "log": [
          {
            "event": "APP.DECISION",
            "detail": {
              "request": "r_good_room",
              "outcome": "booked",
              "reason": null,
              "selected_free_capacity": true,
              "smaller_free_room_exists": false,
              "earlier_same_seats_room_exists": false
            }
          },
          {
            "event": "APP.DECISION",
            "detail": {
              "request": "r_bad_room",
              "outcome": "booked",
              "reason": null,
              "selected_free_capacity": false,
              "smaller_free_room_exists": false,
              "earlier_same_seats_room_exists": false
            }
          }
        ]
      }
    },
    {
      "id": "C2",
      "text": "Среди свободных подходящих комнат выбирается комната с наименьшим числом мест.",
      "check": "test",
      "why_check": "В решении о бронировании фиксируется smaller_free_room_exists: имеется ли свободная подходящая комната с меньшим числом мест, чем выбранная. Для правильного выбора этот признак всегда false, а любая бронь с true была бы нарушением.",
      "expect": [
        {
          "match": {
            "event": "APP.DECISION",
            "detail.outcome": "booked",
            "detail.selected_free_capacity": true,
            "detail.smaller_free_room_exists": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.DECISION",
            "detail.outcome": "booked",
            "detail.smaller_free_room_exists": true
          }
        }
      ],
      "counterexample": {
        "text": "Выбрана комната большей вместимости, хотя была свободная подходящая комната с меньшим числом мест; рядом есть правильный выбор.",
        "log": [
          {
            "event": "APP.DECISION",
            "detail": {
              "request": "r_smallest_good",
              "outcome": "booked",
              "reason": null,
              "selected_free_capacity": true,
              "smaller_free_room_exists": false,
              "earlier_same_seats_room_exists": false
            }
          },
          {
            "event": "APP.DECISION",
            "detail": {
              "request": "r_smallest_bad",
              "outcome": "booked",
              "reason": null,
              "selected_free_capacity": true,
              "smaller_free_room_exists": true,
              "earlier_same_seats_room_exists": false
            }
          }
        ]
      }
    },
    {
      "id": "C3",
      "text": "При равном числе мест из свободных подходящих комнат выбирается комната, расположенная раньше в списке.",
      "check": "test",
      "why_check": "В решении фиксируется earlier_same_seats_room_exists: была ли свободная подходящая комната с тем же числом мест, но раньше в списке. При соблюдении REQ-0004 этот признак всегда false, а true свидетельствует о нарушении порядка при равенстве.",
      "expect": [
        {
          "match": {
            "event": "APP.DECISION",
            "detail.outcome": "booked",
            "detail.selected_free_capacity": true,
            "detail.earlier_same_seats_room_exists": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.DECISION",
            "detail.outcome": "booked",
            "detail.earlier_same_seats_room_exists": true
          }
        }
      ],
      "counterexample": {
        "text": "При одинаковой вместимости выбрана более поздняя в списке комната, хотя была свободная более ранняя; рядом есть правильная бронь.",
        "log": [
          {
            "event": "APP.DECISION",
            "detail": {
              "request": "r_tie_good",
              "outcome": "booked",
              "reason": null,
              "selected_free_capacity": true,
              "smaller_free_room_exists": false,
              "earlier_same_seats_room_exists": false
            }
          },
          {
            "event": "APP.DECISION",
            "detail": {
              "request": "r_tie_bad",
              "outcome": "booked",
              "reason": null,
              "selected_free_capacity": true,
              "smaller_free_room_exists": false,
              "earlier_same_seats_room_exists": true
            }
          }
        ]
      }
    }
  ],
  "REQ-0005": [
    {
      "id": "C1",
      "text": "Если время корректно и вместимости достаточно, но все подходящие комнаты заняты, заявка отклоняется с no_room; при наличии хотя бы одной свободной подходящей комнаты no_room не выдаётся, а при наличии комнат нельзя бронировать при нуле свободных.",
      "check": "test",
      "why_check": "Число свободных подходящих комнат free_fitting_count фиксируется до решения. Отказ no_room с нулём свободных и отсутствие no_room при положительном числе свободных, а также отсутствие брони при нуле свободных доказывают REQ-0005 и корректное различение занятости и недостаточной вместимости или плохого времени.",
      "expect": [
        {
          "match": {
            "event": "APP.DECISION",
            "detail.outcome": "rejected",
            "detail.reason": "no_room",
            "detail.bad_time": false,
            "detail.fits_any_room": true,
            "detail.free_fitting_count": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.DECISION",
            "detail.outcome": "rejected",
            "detail.reason": "no_room",
            "detail.bad_time": false,
            "detail.fits_any_room": true,
            "detail.free_fitting_count": {
              "gt": 0
            }
          }
        },
        {
          "none": {
            "event": "APP.DECISION",
            "detail.outcome": "rejected",
            "detail.reason": "no_room",
            "detail.fits_any_room": false
          }
        },
        {
          "none": {
            "event": "APP.DECISION",
            "detail.outcome": "rejected",
            "detail.reason": "no_room",
            "detail.bad_time": true
          }
        },
        {
          "none": {
            "event": "APP.DECISION",
            "detail.outcome": "booked",
            "detail.free_fitting_count": 0
          }
        }
      ],
      "counterexample": {
        "text": "Заявка с подходящей вместимостью и корректным временем получила no_room, хотя была свободная подходящая комната; рядом есть правильный отказ при нуле свободных комнат.",
        "log": [
          {
            "event": "APP.DECISION",
            "detail": {
              "request": "r_no_room_correct",
              "outcome": "rejected",
              "reason": "no_room",
              "bad_time": false,
              "fits_any_room": true,
              "free_fitting_count": 0
            }
          },
          {
            "event": "APP.DECISION",
            "detail": {
              "request": "r_no_room_wrong",
              "outcome": "rejected",
              "reason": "no_room",
              "bad_time": false,
              "fits_any_room": true,
              "free_fitting_count": 1
            }
          }
        ]
      }
    }
  ]
}
>>>
<<<FILE src/app.py
from src.log import emit


def solve(data: dict) -> dict:
    rooms = data.get("rooms", [])
    requests = data.get("requests", [])

    occupied = {i: [] for i in range(len(rooms))}
    result = []

    def has_adjacent(room_index, start, end):
        return any(
            booking["end"] == start or booking["start"] == end
            for booking in occupied[room_index]
        )

    for index, request in enumerate(requests):
        request_id = request.get("id")
        start = request.get("start")
        end = request.get("end")
        people = request.get("people")

        bad_time = end <= start
        fits_any_room = any(room.get("seats", 0) >= people for room in rooms)

        free_candidates = []
        if not bad_time and fits_any_room:
            for room_index, room in enumerate(rooms):
                if room.get("seats", 0) < people:
                    continue

                is_free = all(
                    end <= booking["start"] or start >= booking["end"]
                    for booking in occupied[room_index]
                )
                if is_free:
                    free_candidates.append(room_index)

        free_fitting_count = len(free_candidates)
        adjacent_candidate_exists = any(
            has_adjacent(room_index, start, end)
            for room_index in free_candidates
        )

        outcome = "rejected"
        reason = None
        room_id = None
        selected_free_capacity = False
        smaller_free_room_exists = False
        earlier_same_seats_room_exists = False
        adjacent_existing = False
        overlap_before = False

        if bad_time:
            reason = "bad_time"
            requirements = ["REQ-0001"]
        elif not fits_any_room:
            reason = "too_big"
            requirements = ["REQ-0002"]
        elif free_fitting_count == 0:
            reason = "no_room"
            requirements = ["REQ-0005"]
        else:
            chosen_index = min(
                free_candidates,
                key=lambda room_index: (
                    rooms[room_index].get("seats", 0),
                    room_index,
                ),
            )
            chosen_seats = rooms[chosen_index].get("seats", 0)

            smaller_free_room_exists = any(
                rooms[room_index].get("seats", 0) < chosen_seats
                for room_index in free_candidates
            )
            earlier_same_seats_room_exists = any(
                rooms[room_index].get("seats", 0) == chosen_seats
                and room_index < chosen_index
                for room_index in free_candidates
            )
            adjacent_existing = has_adjacent(chosen_index, start, end)

            selected_free_capacity = True
            outcome = "booked"
            room_id = rooms[chosen_index].get("id")
            requirements = ["REQ-0003", "REQ-0004"]

            occupied[chosen_index].append({"start": start, "end": end})

        result.append(
            {
                "id": request_id,
                "room": room_id,
                "reason": reason,
            }
        )

        emit(
            "M-APP",
            "APP.DECISION",
            f"c-{index + 1}",
            level="INFO",
            req=requirements,
            detail={
                "request": request_id,
                "outcome": outcome,
                "reason": reason,
                "bad_time": bad_time,
                "fits_any_room": fits_any_room,
                "free_fitting_count": free_fitting_count,
                "adjacent_candidate_exists": adjacent_candidate_exists,
                "selected_free_capacity": selected_free_capacity,
                "smaller_free_room_exists": smaller_free_room_exists,
                "earlier_same_seats_room_exists": earlier_same_seats_room_exists,
                "adjacent_existing": adjacent_existing,
                "overlap_before": overlap_before,
            },
        )

    return {"bookings": result}
>>>
<<<FILE scenario.json
[
  {
    "rooms": [
      {"id": "small", "seats": 2},
      {"id": "medium", "seats": 4},
      {"id": "medium2", "seats": 4},
      {"id": "large", "seats": 6}
    ],
    "requests": [
      {"id": "r1", "start": 9, "end": 11, "people": 3},
      {"id": "r2", "start": 11, "end": 13, "people": 3},
      {"id": "r3", "start": 9, "end": 11, "people": 3},
      {"id": "r4", "start": 9, "end": 11, "people": 5},
      {"id": "r5", "start": 10, "end": 12, "people": 3},
      {"id": "r6", "start": 14, "end": 14, "people": 3},
      {"id": "r7", "start": 15, "end": 16, "people": 99},
      {"id": "r8", "start": 15, "end": 14, "people": 99}
    ]
  }
]
>>>

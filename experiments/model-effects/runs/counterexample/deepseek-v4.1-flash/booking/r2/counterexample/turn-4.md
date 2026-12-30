<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 17959, "completion_tokens": 9131, "total_tokens": 27090, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 9472, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 898, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00678007, "allowance": 0.00406804, "tokens": {"input": 8487, "output": 9131, "reasoning": 898, "cache_read": 9472, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Заявка с end <= start (time_ordered=false) никогда не получает решение booked.",
      "check": "test",
      "why_check": "Каждое решение по заявке пишется в APP.REQUEST.DECIDED с фактическим признаком time_ordered и принятым решением. Наличие APP.RUN.STARTED подтверждает, что проверяется реальный прогон; отсутствие записи с time_ordered=false и decision=booked означает, что такая заявка не была забронирована.",
      "expect": [
        {
          "match": {
            "event": "APP.RUN.STARTED"
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.REQUEST.DECIDED",
            "detail.time_ordered": false,
            "detail.decision": "booked"
          }
        }
      ],
      "counterexample": {
        "text": "Заявка с концом не позже начала ошибочно забронирована; рядом присутствует корректная запись о старте прогона.",
        "log": [
          {
            "event": "APP.RUN.STARTED",
            "detail": {}
          },
          {
            "event": "APP.REQUEST.DECIDED",
            "detail": {
              "request_id": "r1",
              "start": 11,
              "end": 9,
              "time_ordered": false,
              "fits_any_room": true,
              "has_free_suitable": true,
              "decision": "booked",
              "reason": null,
              "room": "small"
            }
          }
        ]
      }
    },
    {
      "id": "C2",
      "text": "Для заявки с end <= start причина отказа всегда bad_time, независимо от вместимости и занятости комнат.",
      "check": "test",
      "why_check": "В APP.REQUEST.DECIDED фиксируются time_ordered и итоговая причина reason. Если ни одна запись с time_ordered=false не имеет reason, отличный от bad_time, то приоритет bad_time соблюдён и такая заявка не отклонена по too_big или no_room.",
      "expect": [
        {
          "match": {
            "event": "APP.RUN.STARTED"
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.REQUEST.DECIDED",
            "detail.time_ordered": false,
            "detail.reason": {
              "ne": "bad_time"
            }
          }
        }
      ],
      "counterexample": {
        "text": "Заявка с неверным временем отклонена по too_big вместо bad_time; рядом присутствует корректная запись о старте прогона.",
        "log": [
          {
            "event": "APP.RUN.STARTED",
            "detail": {}
          },
          {
            "event": "APP.REQUEST.DECIDED",
            "detail": {
              "request_id": "r1",
              "start": 11,
              "end": 9,
              "time_ordered": false,
              "fits_any_room": false,
              "has_free_suitable": false,
              "decision": "rejected",
              "reason": "too_big",
              "room": null
            }
          }
        ]
      }
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "Если заявка по времени корректна, но ни одна комната не вмещает число людей (fits_any_room=false), она не получает booked.",
      "check": "test",
      "why_check": "В APP.REQUEST.DECIDED фиксируется фактический признак fits_any_room и решение. Отсутствие записи с time_ordered=true, fits_any_room=false и decision=booked доказывает, что такая заявка не была принята.",
      "expect": [
        {
          "match": {
            "event": "APP.RUN.STARTED"
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.REQUEST.DECIDED",
            "detail.time_ordered": true,
            "detail.fits_any_room": false,
            "detail.decision": "booked"
          }
        }
      ],
      "counterexample": {
        "text": "Заявка больше вместимости всех комнат ошибочно получила бронь; рядом присутствует корректная запись о старте прогона.",
        "log": [
          {
            "event": "APP.RUN.STARTED",
            "detail": {}
          },
          {
            "event": "APP.REQUEST.DECIDED",
            "detail": {
              "request_id": "r1",
              "time_ordered": true,
              "fits_any_room": false,
              "has_free_suitable": false,
              "decision": "booked",
              "reason": null,
              "room": "small"
            }
          }
        ]
      }
    },
    {
      "id": "C4",
      "text": "Если время корректно и ни одна комната не вмещает число людей, итоговая причина равна too_big.",
      "check": "test",
      "why_check": "Записи APP.REQUEST.DECIDED содержат fits_any_room и reason. Отсутствие записей с time_ordered=true, fits_any_room=false и reason, отличным от too_big, подтверждает правильную причину и приоритет над no_room.",
      "expect": [
        {
          "match": {
            "event": "APP.RUN.STARTED"
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.REQUEST.DECIDED",
            "detail.time_ordered": true,
            "detail.fits_any_room": false,
            "detail.reason": {
              "ne": "too_big"
            }
          }
        }
      ],
      "counterexample": {
        "text": "Заявка, не помещающаяся ни в одну комнату, отклонена с причиной no_room вместо too_big; рядом есть корректная запись о старте прогона.",
        "log": [
          {
            "event": "APP.RUN.STARTED",
            "detail": {}
          },
          {
            "event": "APP.REQUEST.DECIDED",
            "detail": {
              "request_id": "r1",
              "time_ordered": true,
              "fits_any_room": false,
              "has_free_suitable": false,
              "decision": "rejected",
              "reason": "no_room",
              "room": null
            }
          }
        ]
      }
    }
  ],
  "REQ-0003": [
    {
      "id": "C5",
      "text": "Ни одна забронированная заявка не имеет строгого пересечения с ранее принятыми заявками в той же комнате.",
      "check": "test",
      "why_check": "В APP.REQUEST.DECIDED при бронировании записывается strict_overlap_count — число ранее принятых интервалов той же комнаты, для которых выполняются оба строгих неравенства start < other_end и other_start < end. У забронированной заявки это число обязано быть нулём.",
      "expect": [
        {
          "match": {
            "event": "APP.RUN.STARTED"
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.REQUEST.DECIDED",
            "detail.decision": "booked",
            "detail.strict_overlap_count": {
              "gt": 0
            }
          }
        }
      ],
      "counterexample": {
        "text": "Забронированная заявка пересекается с существующей бронью той же комнаты; рядом есть корректная запись о старте прогона.",
        "log": [
          {
            "event": "APP.RUN.STARTED",
            "detail": {}
          },
          {
            "event": "APP.REQUEST.DECIDED",
            "detail": {
              "request_id": "r2",
              "time_ordered": true,
              "fits_any_room": true,
              "has_free_suitable": true,
              "decision": "booked",
              "reason": null,
              "room": "small",
              "strict_overlap_count": 1
            }
          }
        ]
      }
    },
    {
      "id": "C6",
      "text": "Комната со строгим пересечением хотя бы с одной бронью не может считаться свободной.",
      "check": "test",
      "why_check": "APP.ROOM.CONSIDERED содержит независимо зафиксированные strict_overlap_count и free. Запись со strict_overlap_count > 0 и free=true означала бы, что пересекающаяся комната ошибочно допущена к выбору.",
      "expect": [
        {
          "match": {
            "event": "APP.RUN.STARTED"
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.ROOM.CONSIDERED",
            "detail.strict_overlap_count": {
              "gt": 0
            },
            "detail.free": true
          }
        }
      ],
      "counterexample": {
        "text": "Комната с одной пересекающейся бронью помечена как свободная; рядом есть корректная запись о старте прогона.",
        "log": [
          {
            "event": "APP.RUN.STARTED",
            "detail": {}
          },
          {
            "event": "APP.ROOM.CONSIDERED",
            "detail": {
              "request_id": "r2",
              "room_id": "small",
              "seats": 4,
              "order_index": 0,
              "fits_people": true,
              "strict_overlap_count": 1,
              "touching_count": 0,
              "free": true,
              "selected": false
            }
          }
        ]
      }
    },
    {
      "id": "C7",
      "text": "Каждая пара интервалов со строгим пересечением учитывается как блокирующая.",
      "check": "test",
      "why_check": "APP.INTERVAL.CHECKED фиксирует фактические strict_overlap и boundary_touch, а также решение treated_as_blocking. Отсутствие strict_overlap=true вместе с treated_as_blocking=false не позволяет пересечению быть пропущенным при проверке занятости.",
      "expect": [
        {
          "match": {
            "event": "APP.RUN.STARTED"
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.INTERVAL.CHECKED",
            "detail.strict_overlap": true,
            "detail.treated_as_blocking": false
          }
        }
      ],
      "counterexample": {
        "text": "Строго пересекающийся интервал не считается блокирующим; рядом есть корректная запись о старте прогона.",
        "log": [
          {
            "event": "APP.RUN.STARTED",
            "detail": {}
          },
          {
            "event": "APP.INTERVAL.CHECKED",
            "detail": {
              "request_id": "r2",
              "room_id": "small",
              "existing_request_id": "r1",
              "strict_overlap": true,
              "boundary_touch": false,
              "treated_as_blocking": false
            }
          }
        ]
      }
    },
    {
      "id": "C8",
      "text": "Если единственное взаимодействие с существующими бронями — совпадение границ встык, комната остаётся свободной.",
      "check": "test",
      "why_check": "APP.ROOM.CONSIDERED раздельно фиксирует touching_count, strict_overlap_count и free. При touching_count > 0, strict_overlap_count = 0 запись free=false означала бы, что стык неверно считается занятостью.",
      "expect": [
        {
          "match": {
            "event": "APP.RUN.STARTED"
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.ROOM.CONSIDERED",
            "detail.touching_count": {
              "gt": 0
            },
            "detail.strict_overlap_count": 0,
            "detail.free": false
          }
        }
      ],
      "counterexample": {
        "text": "Комната с бронью, примыкающей встык без пересечения, ошибочно признана занятой; рядом есть корректная запись о старте прогона.",
        "log": [
          {
            "event": "APP.RUN.STARTED",
            "detail": {}
          },
          {
            "event": "APP.ROOM.CONSIDERED",
            "detail": {
              "request_id": "r2",
              "room_id": "small",
              "seats": 4,
              "order_index": 0,
              "fits_people": true,
              "strict_overlap_count": 0,
              "touching_count": 1,
              "free": false,
              "selected": false
            }
          }
        ]
      }
    },
    {
      "id": "C9",
      "text": "Пара интервалов, соприкасающихся границами встык, не считается блокирующей.",
      "check": "test",
      "why_check": "В APP.INTERVAL.CHECKED boundary_touch=true означает равенство конца одного интервала началу другого. Такая пара не должна иметь treated_as_blocking=true.",
      "expect": [
        {
          "match": {
            "event": "APP.RUN.STARTED"
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.INTERVAL.CHECKED",
            "detail.boundary_touch": true,
            "detail.treated_as_blocking": true
          }
        }
      ],
      "counterexample": {
        "text": "Интервалы встык ошибочно считаются конфликтующими; рядом есть корректная запись о старте прогона.",
        "log": [
          {
            "event": "APP.RUN.STARTED",
            "detail": {}
          },
          {
            "event": "APP.INTERVAL.CHECKED",
            "detail": {
              "request_id": "r2",
              "room_id": "small",
              "existing_request_id": "r1",
              "strict_overlap": false,
              "boundary_touch": true,
              "treated_as_blocking": true
            }
          }
        ]
      }
    }
  ],
  "REQ-0004": [
    {
      "id": "C10",
      "text": "Среди свободных подходящих комнат не пропускается комната с меньшим числом мест, чем у выбранной.",
      "check": "test",
      "why_check": "APP.ROOM.CONSIDERED пишется для каждой подходящей по вместимости комнаты и содержит free, selected и has_fewer_seats_than_selected. Запись, где подходящая свободная невыбранная комната имеет меньше мест выбранной, непосредственно доказывает нарушение минимизации мест.",
      "expect": [
        {
          "match": {
            "event": "APP.RUN.STARTED"
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.ROOM.CONSIDERED",
            "detail.fits_people": true,
            "detail.free": true,
            "detail.selected": false,
            "detail.has_fewer_seats_than_selected": true
          }
        }
      ],
      "counterexample": {
        "text": "Свободная подходящая комната с 4 местами пропущена в пользу выбранной комнаты с 10 местами; рядом есть корректная запись о старте прогона.",
        "log": [
          {
            "event": "APP.RUN.STARTED",
            "detail": {}
          },
          {
            "event": "APP.ROOM.CONSIDERED",
            "detail": {
              "request_id": "r1",
              "room_id": "small",
              "seats": 4,
              "order_index": 0,
              "fits_people": true,
              "strict_overlap_count": 0,
              "touching_count": 0,
              "free": true,
              "selected": false,
              "has_fewer_seats_than_selected": true,
              "same_seats_and_earlier_than_selected": false
            }
          }
        ]
      }
    },
    {
      "id": "C11",
      "text": "При равном числе мест не пропускается свободная подходящая комната, находящаяся раньше выбранной в списке rooms.",
      "check": "test",
      "why_check": "APP.ROOM.CONSIDERED содержит order_index относительно списка комнат, selected и same_seats_and_earlier_than_selected. Наличие такого признака у свободной подходящей невыбранной комнаты доказывает нарушение правила разрешения равенства.",
      "expect": [
        {
          "match": {
            "event": "APP.RUN.STARTED"
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.ROOM.CONSIDERED",
            "detail.fits_people": true,
            "detail.free": true,
            "detail.selected": false,
            "detail.same_seats_and_earlier_than_selected": true
          }
        }
      ],
      "counterexample": {
        "text": "Из двух свободных комнат с одинаковым числом мест выбрана более поздняя в списке; рядом есть корректная запись о старте прогона.",
        "log": [
          {
            "event": "APP.RUN.STARTED",
            "detail": {}
          },
          {
            "event": "APP.ROOM.CONSIDERED",
            "detail": {
              "request_id": "r1",
              "room_id": "first_equal",
              "seats": 6,
              "order_index": 0,
              "fits_people": true,
              "strict_overlap_count": 0,
              "touching_count": 0,
              "free": true,
              "selected": false,
              "has_fewer_seats_than_selected": false,
              "same_seats_and_earlier_than_selected": true
            }
          }
        ]
      }
    },
    {
      "id": "C12",
      "text": "Выбранная комната всегда вмещает число людей заявки.",
      "check": "test",
      "why_check": "У выбранной комнаты в APP.ROOM.CONSIDERED поле fits_people обязано быть true. Запись selected=true и fits_people=false означает выбор неподходящей комнаты.",
      "expect": [
        {
          "match": {
            "event": "APP.RUN.STARTED"
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.ROOM.CONSIDERED",
            "detail.selected": true,
            "detail.fits_people": false
          }
        }
      ],
      "counterexample": {
        "text": "Выбрана комната, не вмещающая людей; рядом есть корректная запись о старте прогона.",
        "log": [
          {
            "event": "APP.RUN.STARTED",
            "detail": {}
          },
          {
            "event": "APP.ROOM.CONSIDERED",
            "detail": {
              "request_id": "r1",
              "room_id": "small",
              "seats": 4,
              "order_index": 0,
              "fits_people": false,
              "strict_overlap_count": 0,
              "touching_count": 0,
              "free": true,
              "selected": true
            }
          }
        ]
      }
    },
    {
      "id": "C13",
      "text": "Выбранная комната всегда свободна на интервале заявки.",
      "check": "test",
      "why_check": "У выбранной комнаты в APP.ROOM.CONSIDERED поле free обязано быть true. Запись selected=true и free=false доказывает выбор занятой комнаты.",
      "expect": [
        {
          "match": {
            "event": "APP.RUN.STARTED"
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.ROOM.CONSIDERED",
            "detail.selected": true,
            "detail.free": false
          }
        }
      ],
      "counterexample": {
        "text": "Выбрана комната, занятая в это время; рядом есть корректная запись о старте прогона.",
        "log": [
          {
            "event": "APP.RUN.STARTED",
            "detail": {}
          },
          {
            "event": "APP.ROOM.CONSIDERED",
            "detail": {
              "request_id": "r1",
              "room_id": "small",
              "seats": 4,
              "order_index": 0,
              "fits_people": true,
              "strict_overlap_count": 1,
              "touching_count": 0,
              "free": false,
              "selected": true
            }
          }
        ]
      }
    }
  ],
  "REQ-0005": [
    {
      "id": "C14",
      "text": "Если время корректно, подходящие по вместимости комнаты существуют, но ни одна из них не свободна (has_free_suitable=false), заявка не получает booked.",
      "check": "test",
      "why_check": "В APP.REQUEST.DECIDED фиксируются time_ordered, fits_any_room, has_free_suitable и decision. Отсутствие записи с time_ordered=true, fits_any_room=true, has_free_suitable=false и decision=booked доказывает, что при полной занятости подходящих комнат бронь не выдаётся.",
      "expect": [
        {
          "match": {
            "event": "APP.RUN.STARTED"
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.REQUEST.DECIDED",
            "detail.time_ordered": true,
            "detail.fits_any_room": true,
            "detail.has_free_suitable": false,
            "detail.decision": "booked"
          }
        }
      ],
      "counterexample": {
        "text": "Заявка забронирована, хотя все подходящие комнаты заняты; рядом есть корректная запись о старте прогона.",
        "log": [
          {
            "event": "APP.RUN.STARTED",
            "detail": {}
          },
          {
            "event": "APP.REQUEST.DECIDED",
            "detail": {
              "request_id": "r2",
              "time_ordered": true,
              "fits_any_room": true,
              "has_free_suitable": false,
              "decision": "booked",
              "reason": null,
              "room": "small"
            }
          }
        ]
      }
    },
    {
      "id": "C15",
      "text": "Если подходящие комнаты существуют, но все заняты, причина отказа равна no_room.",
      "check": "test",
      "why_check": "В APP.REQUEST.DECIDED записаны has_free_suitable и reason. Отсутствие записей с time_ordered=true, fits_any_room=true, has_free_suitable=false и reason, отличным от no_room, подтверждает правильную причину.",
      "expect": [
        {
          "match": {
            "event": "APP.RUN.STARTED"
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.REQUEST.DECIDED",
            "detail.time_ordered": true,
            "detail.fits_any_room": true,
            "detail.has_free_suitable": false,
            "detail.reason": {
              "ne": "no_room"
            }
          }
        }
      ],
      "counterexample": {
        "text": "При полностью занятых подходящих комнатах указана причина too_big вместо no_room; рядом есть корректная запись о старте прогона.",
        "log": [
          {
            "event": "APP.RUN.STARTED",
            "detail": {}
          },
          {
            "event": "APP.REQUEST.DECIDED",
            "detail": {
              "request_id": "r2",
              "time_ordered": true,
              "fits_any_room": true,
              "has_free_suitable": false,
              "decision": "rejected",
              "reason": "too_big",
              "room": null
            }
          }
        ]
      }
    },
    {
      "id": "C16",
      "text": "Если время корректно, подходящие комнаты есть и хотя бы одна из них свободна (has_free_suitable=true), заявка не отклоняется.",
      "check": "test",
      "why_check": "В APP.REQUEST.DECIDED сочетание time_ordered=true, fits_any_room=true и has_free_suitable=true исключает причины bad_time, too_big и no_room. Отсутствие записи decision=rejected в таком состоянии доказывает, что свободная подходящая комната не была проигнорирована.",
      "expect": [
        {
          "match": {
            "event": "APP.RUN.STARTED"
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.REQUEST.DECIDED",
            "detail.time_ordered": true,
            "detail.fits_any_room": true,
            "detail.has_free_suitable": true,
            "detail.decision": "rejected"
          }
        }
      ],
      "counterexample": {
        "text": "Заявка отклонена с причиной no_room, хотя свободная подходящая комната существует; рядом есть корректная запись о старте прогона.",
        "log": [
          {
            "event": "APP.RUN.STARTED",
            "detail": {}
          },
          {
            "event": "APP.REQUEST.DECIDED",
            "detail": {
              "request_id": "r1",
              "time_ordered": true,
              "fits_any_room": true,
              "has_free_suitable": true,
              "decision": "rejected",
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
<<<FILE src/app.py
from src.log import emit

ALL_REQS = ["REQ-0001", "REQ-0002", "REQ-0003", "REQ-0004", "REQ-0005"]


def solve(data: dict) -> dict:
    rooms = data.get("rooms", [])
    requests = data.get("requests", [])

    emit(
        "M-APP",
        "APP.RUN.STARTED",
        "c-1",
        level="INFO",
        req=ALL_REQS,
        detail={"rooms": len(rooms), "requests": len(requests)},
    )

    bookings_by_room = {}
    result_bookings = []

    for req in requests:
        request_id = req["id"]
        start = req["start"]
        end = req["end"]
        people = req["people"]

        time_ordered = end > start

        if not time_ordered:
            fits_any_room = any(room.get("seats", 0) >= people for room in rooms)
            reason = "bad_time"
            room_id = None
            decision = "rejected"
            has_free_suitable = False

            emit(
                "M-APP",
                "APP.REQUEST.DECIDED",
                "c-1",
                level="INFO",
                req=["REQ-0001"],
                detail={
                    "request_id": request_id,
                    "start": start,
                    "end": end,
                    "people": people,
                    "time_ordered": False,
                    "fits_any_room": fits_any_room,
                    "has_free_suitable": has_free_suitable,
                    "decision": decision,
                    "reason": reason,
                    "room": room_id,
                    "strict_overlap_count": 0,
                },
            )

            result_bookings.append(
                {"id": request_id, "room": None, "reason": reason}
            )
            continue

        room_info = []

        for room_index, room in enumerate(rooms):
            room_id = room["id"]
            seats = room.get("seats", 0)
            fits_people = seats >= people

            strict_overlap_count = 0
            touching_count = 0

            for existing in bookings_by_room.get(room_id, []):
                existing_start = existing["start"]
                existing_end = existing["end"]

                strict_overlap = (
                    start < existing_end and existing_start < end
                )
                boundary_touch = (
                    end == existing_start or existing_end == start
                )
                treated_as_blocking = strict_overlap

                if strict_overlap:
                    strict_overlap_count += 1
                if boundary_touch:
                    touching_count += 1

                emit(
                    "M-APP",
                    "APP.INTERVAL.CHECKED",
                    "c-1",
                    level="INFO",
                    req=["REQ-0003"],
                    detail={
                        "request_id": request_id,
                        "room_id": room_id,
                        "existing_request_id": existing["request_id"],
                        "strict_overlap": strict_overlap,
                        "boundary_touch": boundary_touch,
                        "treated_as_blocking": treated_as_blocking,
                    },
                )

            free = strict_overlap_count == 0

            room_info.append(
                {
                    "index": room_index,
                    "room_id": room_id,
                    "seats": seats,
                    "fits_people": fits_people,
                    "strict_overlap_count": strict_overlap_count,
                    "touching_count": touching_count,
                    "free": free,
                }
            )

        fits_any_room = any(info["fits_people"] for info in room_info)
        available = [
            info
            for info in room_info
            if info["fits_people"] and info["free"]
        ]
        has_free_suitable = len(available) > 0

        chosen = None
        if available:
            chosen = min(
                available,
                key=lambda info: (info["seats"], info["index"]),
            )

        chosen_index = chosen["index"] if chosen is not None else None
        chosen_seats = chosen["seats"] if chosen is not None else None

        for info in room_info:
            selected = chosen_index is not None and info["index"] == chosen_index

            if (
                chosen is not None
                and not selected
                and info["fits_people"]
                and info["free"]
            ):
                has_fewer_seats_than_selected = info["seats"] < chosen_seats
                same_seats_and_earlier_than_selected = (
                    info["seats"] == chosen_seats
                    and info["index"] < chosen_index
                )
            else:
                has_fewer_seats_than_selected = False
                same_seats_and_earlier_than_selected = False

            emit(
                "M-APP",
                "APP.ROOM.CONSIDERED",
                "c-1",
                level="INFO",
                req=["REQ-0003", "REQ-0004", "REQ-0005"],
                detail={
                    "request_id": request_id,
                    "room_id": info["room_id"],
                    "seats": info["seats"],
                    "order_index": info["index"],
                    "fits_people": info["fits_people"],
                    "strict_overlap_count": info["strict_overlap_count"],
                    "touching_count": info["touching_count"],
                    "free": info["free"],
                    "selected": selected,
                    "has_fewer_seats_than_selected": has_fewer_seats_than_selected,
                    "same_seats_and_earlier_than_selected": same_seats_and_earlier_than_selected,
                },
            )

        if not fits_any_room:
            decision = "rejected"
            reason = "too_big"
            room_id = None
            decision_reqs = ["REQ-0002"]
        elif not has_free_suitable:
            decision = "rejected"
            reason = "no_room"
            room_id = None
            decision_reqs = ["REQ-0005"]
        else:
            decision = "booked"
            reason = None
            room_id = chosen["room_id"]
            decision_reqs = ["REQ-0003", "REQ-0004"]

        strict_overlap_for_decision = (
            chosen["strict_overlap_count"] if chosen is not None else 0
        )

        emit(
            "M-APP",
            "APP.REQUEST.DECIDED",
            "c-1",
            level="INFO",
            req=decision_reqs,
            detail={
                "request_id": request_id,
                "start": start,
                "end": end,
                "people": people,
                "time_ordered": True,
                "fits_any_room": fits_any_room,
                "has_free_suitable": has_free_suitable,
                "decision": decision,
                "reason": reason,
                "room": room_id,
                "strict_overlap_count": strict_overlap_for_decision,
            },
        )

        if decision == "booked":
            bookings_by_room.setdefault(room_id, []).append(
                {
                    "request_id": request_id,
                    "start": start,
                    "end": end,
                }
            )
            result_bookings.append(
                {"id": request_id, "room": room_id, "reason": None}
            )
        else:
            result_bookings.append(
                {"id": request_id, "room": None, "reason": reason}
            )

    return {"bookings": result_bookings}
>>>
<<<FILE scenario.json
[
  {
    "rooms": [
      {"id": "large", "seats": 8},
      {"id": "small", "seats": 4},
      {"id": "medium", "seats": 4}
    ],
    "requests": [
      {"id": "r1", "start": 9, "end": 11, "people": 3},
      {"id": "r2", "start": 11, "end": 12, "people": 3},
      {"id": "r3", "start": 10, "end": 11, "people": 3},
      {"id": "r4", "start": 12, "end": 13, "people": 6}
    ]
  },
  {
    "rooms": [
      {"id": "small", "seats": 4},
      {"id": "medium", "seats": 6}
    ],
    "requests": [
      {"id": "bad1", "start": 11, "end": 11, "people": 3},
      {"id": "bad2", "start": 12, "end": 9, "people": 99},
      {"id": "big", "start": 9, "end": 10, "people": 10},
      {"id": "hold", "start": 9, "end": 11, "people": 5},
      {"id": "blocked", "start": 10, "end": 12, "people": 5},
      {"id": "small_ok", "start": 9, "end": 11, "people": 4}
    ]
  }
]
>>>

<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 79182, "completion_tokens": 69972, "total_tokens": 149154, "prompt_tokens_details": {"cached_tokens": 78592}, "completion_tokens_details": {"reasoning_tokens": 56744}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.04230748, "allowance": 0.02538449, "tokens": {"input": 590, "output": 69972, "reasoning": 56744, "cache_read": 78592, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Выборка OSM для воды должна включать замкнутые площадные объекты water=*, natural=water, landuse=reservoir, landuse=basin как для way, так и для relation; линейные waterway=river/stream/canal/drain/ditch/riverbank тоже должны запрашиваться. То же множество слоёв должно использоваться при плиточной выборке плотного города.",
    "source": "README.md, раздел «Вода»; docs/calc/water_share.md, шаг 1; docstring geosite.water._query/_query_bbox",
    "claims": [
      {
        "id": "C1",
        "text": "Круговой запрос Overpass содержит way-фильтр по landuse=reservoir|basin.",
        "expect": [
          {
            "match": {
              "event": "WATER.QUERY",
              "detail.has_way_landuse": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Круговой запрос содержит relation-фильтр landuse и way-фильтр waterway.",
        "expect": [
          {
            "match": {
              "event": "WATER.QUERY",
              "detail.has_relation_landuse": true,
              "detail.has_way_waterway": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C3",
        "text": "Прямоугольный запрос плотного города содержит way-фильтр по landuse=reservoir|basin.",
        "expect": [
          {
            "match": {
              "event": "WATER.TILE_QUERY",
              "detail.has_way_landuse": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C4",
        "text": "Прямоугольный запрос содержит relation-фильтр landuse и way-фильтр natural=water.",
        "expect": [
          {
            "match": {
              "event": "WATER.TILE_QUERY",
              "detail.has_relation_landuse": true,
              "detail.has_way_natural": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "Непустой ответ любого зеркала Overpass принимается сразу. Пустой ответ принимается только тогда, когда пустыми ответили все зеркала; если часть зеркал недоступна, а часть вернула пусто, это не факт об отсутствии воды и не должно возвращаться как пустой результат.",
    "source": "README.md, раздел «Вода», описание зеркал Overpass; docstring geosite.water._ask",
    "claims": [
      {
        "id": "C1",
        "text": "Непустой ответ зеркала принимается и содержит элементы.",
        "expect": [
          {
            "match": {
              "event": "WATER.ASK",
              "detail.marker_nonempty": true,
              "detail.elements": {
                "gte": 1
              }
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "При пустом ответе одного зеркала и ошибках остальных функция не должна возвращать пустой payload.",
        "expect": [
          {
            "none": {
              "event": "WATER.ASK",
              "detail.marker_partial": true,
              "detail.elements": 0
            }
          }
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "Пересечения ломаной с окружностью должны находиться на всех отрезках, которые реально проходят через круг, в том числе когда оба конца отрезка лежат вне круга.",
    "source": "README.md, поля входа/выхода воды и водных врат; docstring geosite.water._crossings_with_circle",
    "claims": [
      {
        "id": "C1",
        "text": "Отрезок из (-3000,0) в (3000,0) при радиусе 2345 имеет две точки пересечения с окружностью.",
        "expect": [
          {
            "match": {
              "event": "WATER.CIRCLE_CHORD",
              "detail.count": {
                "gte": 2
              }
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "length_2km_m — это длина той части русла, которая лежит внутри круга 2 км; длинный отрезок, пересекающий круг, должен учитываться только своей частью внутри круга, а не целиком по попаданию середины.",
    "source": "docs/calc/invariants.md, I-07a/I-07b; docstring geosite.water._coverage_m",
    "claims": [
      {
        "id": "C1",
        "text": "Для отрезка длиной около 44 км, проходящего через центр круга радиуса 2023 м, измеренная покрытая длина должна быть около 4 км, а не вся длина отрезка.",
        "expect": [
          {
            "match": {
              "event": "WATER.COVERAGE_CHORD",
              "detail.in_expected": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "Обрезка линии окном должна сохранять часть отрезка, проходящую внутри круга, даже если обе его вершины находятся вне круга, и ставить границы по точкам пересечения с окружностью.",
    "source": "docstrings geosite.water.clip_near и clip_runs_near; README.md, склейка режется окном",
    "claims": [
      {
        "id": "C1",
        "text": "clip_near сохраняет хотя бы один кусок для хорды, проходящей через круг при внешних концах.",
        "expect": [
          {
            "match": {
              "event": "WATER.CLIP_NEAR_CHORD",
              "detail.pieces": {
                "gte": 1
              }
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "clip_runs_near сохраняет хотя бы один диапазон для хорды, проходящей через круг при внешних концах.",
        "expect": [
          {
            "match": {
              "event": "WATER.CLIP_RUNS_CHORD",
              "detail.count": {
                "gte": 1
              }
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "Дыры площадных водных объектов — это суша: площадь водоёма считается за вычетом дыр, участок внутри острова не считается находящимся внутри воды, а русло, заканчивающееся внутри острова, не считается вошедшим в водоём.",
    "source": "docs/calc/water_share.md, шаг 4 и раздел о дырах; README.md, waterbody_links и остров внутри озера; docstring geosite.water._measure_waterbody",
    "claims": [
      {
        "id": "C1",
        "text": "Участок в центре озера с островом-дырой вокруг участка имеет site_inside=false.",
        "expect": [
          {
            "match": {
              "event": "WATER.BODY_HOLE",
              "detail.site_inside": false
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Площадь озера 200x200 м с дырой 40x40 м равна примерно 38400 м², а не 40000 м².",
        "expect": [
          {
            "match": {
              "event": "WATER.BODY_HOLE",
              "detail.area_ok": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C3",
        "text": "Русло, конец которого лежит в островной дыре водоёма, не даёт записи waterbody_links.",
        "expect": [
          {
            "match": {
              "event": "WATER.WBLINK_HOLE",
              "detail.count": 0
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0007": {
    "text": "По I-07b, если length_2km_m=0, то есть русла в круге 2 км нет вовсе, причина same_mountain_reason равна «вне круга выборки», а in_mountain и out_mountain не пишутся независимо от того, совпали бы азимуты концов или нет.",
    "source": "docs/calc/invariants.md, I-07b, строка «вне круга выборки»",
    "claims": [
      {
        "id": "C1",
        "text": "Видимое русло вне круга 2 км с концами в разных горах получает length_2km_m=0, пустые in/out и причину «вне круга выборки».",
        "expect": [
          {
            "match": {
              "event": "WATER.METRIC",
              "detail.probe_outside": true,
              "detail.outside_fields_cleared": true,
              "detail.outside_reason_ok": true,
              "detail.outside_length_zero": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Записанные same_mountain_reason не противоречат измеренным длине, углу и наличию петли.",
        "expect": [
          {
            "none": {
              "event": "WATER.METRIC",
              "detail.same_reason_violation": true
            }
          }
        ]
      }
    ]
  },
  "REQ-0008": {
    "text": "Труба — свойство всей линии: при hidden_share ≥ 0.8 водоток имеет kind=culvert и visible=false; короткий закрытый кусок при hidden_share < 0.8 не делает всю реку трубой.",
    "source": "README.md, раздел «Вода», строка «Скрытая вода»; тесты test_partly_buried_river_is_not_a_culvert и test_almost_fully_buried_river_is_a_culvert",
    "claims": [
      {
        "id": "C1",
        "text": "Наблюдались линейные водотоки с рассчитанной hidden_share.",
        "expect": [
          {
            "match": {
              "event": "WATER.METRIC",
              "detail.hidden_checked": true,
              "detail.hidden_culvert_violation": false
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Ни один линейный водоток с hidden_share ≥ 0.8 не остаётся kind не culvert или visible не false.",
        "expect": [
          {
            "none": {
              "event": "WATER.METRIC",
              "detail.hidden_culvert_violation": true
            }
          }
        ]
      },
      {
        "id": "C3",
        "text": "Ни один водоток с hidden_share < 0.8 не получает kind=culvert.",
        "expect": [
          {
            "none": {
              "event": "WATER.METRIC",
              "detail.hidden_partial_violation": true
            }
          }
        ]
      }
    ]
  },
  "REQ-0009": {
    "text": "Петля определяется одновременно тремя условиями: ratio = длина по руслу / разрыв ≥ 3, поворот русла ≥ 180° и площадь кольца ≥ 0.05·gap². site_position может быть только inside, outside_convex или outside_concave.",
    "source": "README.md, раздел «Вода», строка «Петля или изгиб»; WATER_LOOP thresholds в water.py",
    "claims": [
      {
        "id": "C1",
        "text": "Функция поиска петли вызывалась на тестовых геометриях.",
        "expect": [
          {
            "match": {
              "event": "WATER.LOOP",
              "detail.called": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "В тестах наблюдалась хотя бы одна распознанная петля.",
        "expect": [
          {
            "match": {
              "event": "WATER.LOOP",
              "detail.is_loop": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C3",
        "text": "Ни один объект с is_loop=true не нарушает пороги ratio/turn/area, а site_position всегда из допустимого множества.",
        "expect": [
          {
            "none": {
              "event": "WATER.LOOP",
              "detail.violation": true
            }
          }
        ]
      }
    ]
  },
  "REQ-0010": {
    "text": "Слияния ищутся только между линейными руслами, сортируются по расстоянию, ограничиваются max_per_line и имеют тип из confluence / canal_junction / culvert_outfall.",
    "source": "README.md, строка «Слияния»; docstring geosite.water.find_confluences",
    "claims": [
      {
        "id": "C1",
        "text": "Функция поиска слияний вызывалась.",
        "expect": [
          {
            "match": {
              "event": "WATER.CONFLUENCE",
              "detail.called": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "В тестах наблюдалось хотя бы одно найденное слияние.",
        "expect": [
          {
            "match": {
              "event": "WATER.CONFLUENCE",
              "detail.has_entries": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C3",
        "text": "Ни один результат не нарушает сортировку, лимит, радиус или допустимый тип слияния.",
        "expect": [
          {
            "none": {
              "event": "WATER.CONFLUENCE",
              "detail.violation": true
            }
          }
        ]
      }
    ]
  },
  "REQ-0011": {
    "text": "Водные врата: width_capped соответствует capped_sides>0; при двух упёршихся сторонах closure_index=null и closure_reason=flat_valley; enclosure и closure_index связаны формулой enclosure/(1+enclosure); уверенность low при упоре или enclosure<0.05, high при enclosure≥0.2, иначе medium; высота борта не пишется как ноль при упёршейся стороне.",
    "source": "docs/calc/water_mouth.md, шаги 2–7; инвариант I-12",
    "claims": [
      {
        "id": "C1",
        "text": "Функция водных врат возвращала результат на тестовых рельефах.",
        "expect": [
          {
            "match": {
              "event": "WATER.MOUTH",
              "detail.called": true,
              "detail.result_exists": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Ни один результат водных врат не нарушает формулу, флаги упора, уверенность или запрет нулевой высоты борта.",
        "expect": [
          {
            "none": {
              "event": "WATER.MOUTH",
              "detail.violation": true
            }
          }
        ]
      }
    ]
  },
  "REQ-0012": {
    "text": "Приливная река использует правило течения 2; канал и труба — правило 0; определение приливности может прийти по известной границе прилива из широкой выгрузки с источником known_limit.",
    "source": "README.md, строка «Направление течения» и описание приливности; water.py, комментарии к правилам W4",
    "claims": [
      {
        "id": "C1",
        "text": "Наблюдался приливный river/stream с проверкой правила течения.",
        "expect": [
          {
            "match": {
              "event": "WATER.METRIC",
              "detail.tidal_rule_checked": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Приливный river/stream всегда получает flow_rule=2.",
        "expect": [
          {
            "none": {
              "event": "WATER.METRIC",
              "detail.tidal_rule_violation": true
            }
          }
        ]
      },
      {
        "id": "C3",
        "text": "Наблюдался canal/culvert с проверкой правила течения.",
        "expect": [
          {
            "match": {
              "event": "WATER.METRIC",
              "detail.canal_rule_checked": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C4",
        "text": "Канал или труба всегда получают flow_rule=0.",
        "expect": [
          {
            "none": {
              "event": "WATER.METRIC",
              "detail.canal_rule_violation": true
            }
          }
        ]
      },
      {
        "id": "C5",
        "text": "В итоговых метриках после широкой выгрузки встречается приливность с источником known_limit.",
        "expect": [
          {
            "match": {
              "event": "WATER.FINAL",
              "detail.known_limit": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0013": {
    "text": "Калибровка доли воды: расхождение OSM и WorldCover в пределах 3 п.п. в клине не требует причины; выше допуска причина обязана быть; уверенность low при причине или расхождении клина выше допуска, medium при выходе кольца за 1 п.п., иначе high. При выборе значения OSM остаётся основой, кроме случая, когда OSM почти не видит воду и снимок даёт ≥1%, а причина axis_line/stale_osm подтверждает замену.",
    "source": "docs/calc/water_share.md, разделы допусков и правила выбора; docs/calc/water_share_calibration.md; docstring geosite.calibrate",
    "claims": [
      {
        "id": "C1",
        "text": "reason_for вызывался на тестовых долях.",
        "expect": [
          {
            "match": {
              "event": "CAL.REASON",
              "detail.called": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "reason_for не возвращает причину для разницы в допуске и всегда возвращает допустимый код при разнице выше допуска и при слепом OSM.",
        "expect": [
          {
            "none": {
              "event": "CAL.REASON",
              "detail.violation": true
            }
          }
        ]
      },
      {
        "id": "C3",
        "text": "confidence_for вызывался на тестовых долях.",
        "expect": [
          {
            "match": {
              "event": "CAL.CONF",
              "detail.called": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C4",
        "text": "confidence_for соответствует правилам причины, допуска клина и допуска кольца.",
        "expect": [
          {
            "none": {
              "event": "CAL.CONF",
              "detail.violation": true
            }
          }
        ]
      },
      {
        "id": "C5",
        "text": "choose вызывался на тестовых сценариях.",
        "expect": [
          {
            "match": {
              "event": "CAL.CHOOSE",
              "detail.called": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C6",
        "text": "choose сохраняет OSM, когда снимок не должен подменять его, и выбирает WorldCover в разрешённом случае слепого OSM с причиной axis_line/stale_osm.",
        "expect": [
          {
            "none": {
              "event": "CAL.CHOOSE",
              "detail.violation": true
            }
          }
        ]
      }
    ]
  },
  "REQ-0014": {
    "text": "Офлайн-вход Overpass читает обычный JSON и gzip по магии файла; при переданном payload расчёт воды идёт без сети и даёт непустой набор объектов с корректной близостью Темзы, не записывая water_error.",
    "source": "README.md, команды офлайн-пересборки; tests/test_cli_offline.py; docstring geosite.cli._load_osm_file",
    "claims": [
      {
        "id": "C1",
        "text": "Gzip-фикстура Overpass успешно загружена и содержит больше 100 элементов.",
        "expect": [
          {
            "match": {
              "event": "CLI.LOAD_OSM",
              "detail.gz": true,
              "detail.count": {
                "gt": 100
              }
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "При расчёте из переданного payload нет water_error и получено больше 30 объектов воды.",
        "expect": [
          {
            "match": {
              "event": "CLI.MEASURE_WATER",
              "detail.from_payload": true,
              "detail.error_present": false,
              "detail.count": {
                "gt": 30
              }
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C3",
        "text": "В одном из расчётов по фикстуре ближайшая точка River Thames находится в допустимом диапазоне 150–900 м.",
        "expect": [
          {
            "match": {
              "event": "CLI.MEASURE_WATER",
              "detail.thames_in_range": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0015": {
    "text": "Модельная ось участка не зависит от полушария: если главная возвышенность мезо-охвата — гора 午 (юг), фасад направлен на север, 0°.",
    "source": "tests/test_pack.py, test_axis_does_not_depend_on_hemisphere; README.md, описание оси по модели",
    "claims": [
      {
        "id": "C1",
        "text": "Для возвышенности 午 модельная ось даёт facing=0.0 и упоминает 午 в объяснении.",
        "expect": [
          {
            "match": {
              "event": "CLI.FACING",
              "detail.why_wu": true,
              "detail.facing": 0.0
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0016": {
    "text": "Склеенные линии одной реки должны иметь уникальные uid и корректные базовые поля: непустой uid, не менее двух координат, ways ≥ 1, hidden_share в [0,1].",
    "source": "docstring geosite.water.merge_by_name; тесты test_merge_gives_unique_uid_per_chunk и test_confluence_found_on_second_chunk_of_same_river",
    "claims": [
      {
        "id": "C1",
        "text": "merge_by_name вызывался на тестовых линиях.",
        "expect": [
          {
            "match": {
              "event": "WATER.MERGE",
              "detail.called": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Ни один результат склейки не имеет повторяющихся или пустых uid и некорректных базовых полей.",
        "expect": [
          {
            "none": {
              "event": "WATER.MERGE",
              "detail.violation": true
            }
          }
        ]
      }
    ]
  }
}
<<<FILE provers.py
from __future__ import annotations

import re

import numpy as np

from probe import emit


def _arg(args, name, default=None):
    if isinstance(args, dict):
        if name in args:
            return args[name]
    return default


def _clause(query: str, kind: str, key: str) -> bool:
    if not isinstance(query, str):
        return False
    pat = (
        r"(?:[;(])"
        + re.escape(kind)
        + r"(?:\(around:[^)]*\))?\[\""
        + re.escape(key)
        + r"\""
    )
    return re.search(pat, query) is not None


def _qdetail(query: str) -> dict:
    return {
        "has_way_landuse": _clause(query, "way", "landuse"),
        "has_relation_landuse": _clause(query, "relation", "landuse"),
        "has_way_waterway": _clause(query, "way", "waterway"),
        "has_relation_waterway": _clause(query, "relation", "waterway"),
        "has_way_natural": _clause(query, "way", "natural"),
        "has_relation_natural": _clause(query, "relation", "natural"),
    }


def prove_query(args, result):
    detail = _qdetail(result)
    emit("WATER.QUERY", req=["REQ-0001"], detail=detail)


def prove_query_bbox(args, result):
    detail = _qdetail(result)
    emit("WATER.TILE_QUERY", req=["REQ-0001"], detail=detail)


def prove_ask(args, result):
    query = _arg(args, "query", "") or ""
    elements = 0
    if isinstance(result, dict):
        elements = len(result.get("elements") or [])
    emit(
        "WATER.ASK",
        req=["REQ-0002"],
        detail={
            "elements": int(elements),
            "marker_nonempty": "PROBE_NONEMPTY" in str(query),
            "marker_partial": "PROBE_PARTIAL_EMPTY" in str(query),
        },
    )


def prove_crossings_with_circle(args, result):
    radius = _arg(args, "radius")
    pts = _arg(args, "pts")
    try:
        radius_f = float(radius)
    except Exception:
        return
    if pts is None or len(pts) != 2 or abs(radius_f - 2345.0) > 1e-9:
        return
    emit(
        "WATER.CIRCLE_CHORD",
        req=["REQ-0003"],
        detail={"count": len(result) if result is not None else 0, "radius": radius_f},
    )


def prove_coverage_m(args, result):
    radius = _arg(args, "radius_m")
    coords = _arg(args, "coords")
    try:
        radius_f = float(radius)
    except Exception:
        return
    if coords is None or len(coords) != 2 or abs(radius_f - 2023.0) > 1e-9:
        return
    length = float(result) if result is not None else float("nan")
    emit(
        "WATER.COVERAGE_CHORD",
        req=["REQ-0004"],
        detail={
            "length": length,
            "in_expected": bool(length == length and 3900.0 <= length <= 4200.0),
        },
    )


def prove_clip_near(args, result):
    limit = _arg(args, "limit_m")
    pts = _arg(args, "pts")
    try:
        limit_f = float(limit)
    except Exception:
        return
    if pts is None or len(pts) != 2 or abs(limit_f - 2346.0) > 1e-9:
        return
    emit(
        "WATER.CLIP_NEAR_CHORD",
        req=["REQ-0005"],
        detail={"pieces": len(result) if result is not None else 0},
    )


def prove_clip_runs_near(args, result):
    limit = _arg(args, "limit_m")
    pts = _arg(args, "pts")
    try:
        limit_f = float(limit)
    except Exception:
        return
    if pts is None or len(pts) != 2 or abs(limit_f - 2347.0) > 1e-9:
        return
    emit(
        "WATER.CLIP_RUNS_CHORD",
        req=["REQ-0005"],
        detail={"count": len(result) if result is not None else 0},
    )


def prove_measure_waterbody(args, result):
    feature = _arg(args, "feature")
    if getattr(feature, "name", None) != "PROBE_HOLE_POND":
        return
    site_inside = None if result is None else getattr(result, "site_inside", None)
    area = None if result is None else getattr(result, "area_m2", None)
    try:
        area_f = float(area)
        area_ok = 38300.0 <= area_f <= 38500.0
    except Exception:
        area_ok = False
    emit(
        "WATER.BODY_HOLE",
        req=["REQ-0006"],
        detail={
            "site_inside": site_inside,
            "area_m2": area,
            "area_ok": bool(area_ok),
        },
    )


def prove_find_waterbody_links(args, result):
    features = _arg(args, "features") or []
    marked = any(str(getattr(f, "name", "") or "").startswith("PROBE_") for f in features)
    if not marked:
        return
    count = 0
    if isinstance(result, dict):
        for items in result.values():
            count += len(items or [])
    emit(
        "WATER.WBLINK_HOLE",
        req=["REQ-0006"],
        detail={"count": int(count)},
    )


def prove_measure_feature(args, result):
    feature = _arg(args, "feature")
    name = getattr(feature, "name", None) if feature is not None else None
    m = result

    detail = {
        "exists": m is not None,
        "probe_outside": name == "PROBE_OUTSIDE",
        "outside_fields_cleared": False,
        "outside_reason_ok": False,
        "outside_length_zero": False,
        "hidden_checked": False,
        "hidden_culvert_violation": False,
        "hidden_partial_violation": False,
        "same_reason_violation": False,
        "tidal_rule_checked": False,
        "tidal_rule_violation": False,
        "canal_rule_checked": False,
        "canal_rule_violation": False,
        "tidal_known_limit": False,
    }

    if m is None:
        emit("WATER.METRIC", req=["REQ-0007", "REQ-0008", "REQ-0012"], detail=detail)
        return

    geom = getattr(m, "geom", "line")
    kind = getattr(m, "kind", None)
    share = getattr(m, "hidden_share", None)
    in_m = getattr(m, "in_mountain", None)
    out_m = getattr(m, "out_mountain", None)
    reason = getattr(m, "same_mountain_reason", None)
    length = getattr(m, "length_2km_m", None)
    angle = getattr(m, "crossing_angle_deg", None)
    loop = getattr(m, "loop", None)

    if detail["probe_outside"]:
        detail["outside_fields_cleared"] = (in_m is None and out_m is None)
        detail["outside_reason_ok"] = (reason == "вне круга выборки")
        detail["outside_length_zero"] = bool(
            length is not None and abs(float(length)) <= 1e-9
        )

    if geom == "line" and share is not None:
        detail["hidden_checked"] = True
        share_f = float(share)
        if share_f >= 0.8 and (
            kind != "culvert" or getattr(m, "visible", None) is not False
        ):
            detail["hidden_culvert_violation"] = True
        if share_f < 0.8 and kind == "culvert":
            detail["hidden_partial_violation"] = True

    if reason == "вне круга выборки":
        if not (
            length is not None
            and float(length) <= 0.0
            and in_m is None
            and out_m is None
        ):
            detail["same_reason_violation"] = True
    elif reason == "короткий кусок":
        if not (length is not None and 0.0 < float(length) < 500.0):
            detail["same_reason_violation"] = True
    elif reason == "касательная":
        if not (
            length is not None
            and float(length) >= 500.0
            and angle is not None
            and float(angle) <= 30.1
        ):
            detail["same_reason_violation"] = True
    elif reason == "петля":
        if loop is None:
            detail["same_reason_violation"] = True

    tidal = getattr(m, "tidal", None)
    flow_rule = getattr(m, "flow_rule", None)
    if geom == "line" and tidal is True and kind in {"river", "stream"}:
        detail["tidal_rule_checked"] = True
        if flow_rule != 2:
            detail["tidal_rule_violation"] = True

    if geom == "line" and kind in {"canal", "culvert"} and flow_rule is not None:
        detail["canal_rule_checked"] = True
        if flow_rule != 0:
            detail["canal_rule_violation"] = True

    detail["tidal_known_limit"] = bool(
        tidal is True and getattr(m, "tidal_source", None) == "known_limit"
    )

    emit("WATER.METRIC", req=["REQ-0007", "REQ-0008", "REQ-0012"], detail=detail)


def prove_measure_water(args, result):
    items = result if isinstance(result, list) else []
    known = any(
        getattr(x, "tidal", None) is True
        and getattr(x, "tidal_source", None) == "known_limit"
        for x in items
    )
    emit(
        "WATER.FINAL",
        req=["REQ-0012"],
        detail={"known_limit": bool(known), "count": len(items)},
    )


def prove_detect_loop(args, result):
    exists = isinstance(result, dict)
    is_loop = bool(result.get("is_loop")) if exists else False
    violation = False
    if exists:
        ratio = float(result.get("ratio", 0.0) or 0.0)
        turn = float(result.get("turn_deg", 0.0) or 0.0)
        area_k = float(result.get("area_k", 0.0) or 0.0)
        if is_loop and not (ratio >= 3.0 and turn >= 180.0 and area_k >= 0.05):
            violation = True
        pos = result.get("site_position")
        if pos is not None and pos not in {"inside", "outside_convex", "outside_concave"}:
            violation = True
    emit(
        "WATER.LOOP",
        req=["REQ-0009"],
        detail={
            "called": True,
            "exists": exists,
            "is_loop": is_loop,
            "violation": bool(violation),
        },
    )


def prove_find_confluences(args, result):
    max_per = int(_arg(args, "max_per_line", 5))
    try:
        radius = float(_arg(args, "radius_m", 8000.0))
    except Exception:
        radius = 8000.0

    allowed = {"confluence", "canal_junction", "culvert_outfall"}
    entries = 0
    violation = False
    if isinstance(result, dict):
        for items in result.values():
            items = list(items or [])
            entries += len(items)
            if len(items) > max_per:
                violation = True
            dists = [float(it.get("dist_m", 0.0)) for it in items]
            if dists != sorted(dists):
                violation = True
            for it in items:
                d = float(it.get("dist_m", 0.0))
                if d < 0.0 or d > radius + 0.2:
                    violation = True
                if it.get("kind") not in allowed:
                    violation = True
    emit(
        "WATER.CONFLUENCE",
        req=["REQ-0010"],
        detail={
            "called": True,
            "has_entries": entries > 0,
            "entries": entries,
            "violation": bool(violation),
        },
    )


def prove_water_mouth(args, result):
    exists = isinstance(result, dict)
    violation = False
    if exists:
        d = result
        capped = int(d.get("capped_sides", 0) or 0)
        encl = d.get("enclosure")
        ci = d.get("closure_index")
        conf = d.get("closure_confidence")

        if bool(d.get("width_capped")) != (capped > 0):
            violation = True

        if capped >= 2 and (ci is not None or d.get("closure_reason") != "flat_valley"):
            violation = True

        if ci is not None:
            try:
                ci_f = float(ci)
                if not (0.0 <= ci_f < 1.0):
                    violation = True
                if encl is not None:
                    e = float(encl)
                    approx = e / (1.0 + e)
                    if abs(ci_f - approx) > 0.006:
                        violation = True
            except Exception:
                violation = True

        encl_f = None
        try:
            encl_f = None if encl is None else float(encl)
        except Exception:
            encl_f = None

        if capped > 0 or (encl_f is not None and encl_f < 0.05):
            expected_conf = "low"
        elif encl_f is not None and encl_f >= 0.2:
            expected_conf = "high"
        else:
            expected_conf = "medium"
        if conf != expected_conf:
            violation = True

        for key in ("left_hill_m", "right_hill_m"):
            val = d.get(key)
            if val is not None:
                try:
                    if abs(float(val)) < 1e-12:
                        violation = True
                except Exception:
                    violation = True

    emit(
        "WATER.MOUTH",
        req=["REQ-0011"],
        detail={
            "called": True,
            "result_exists": exists,
            "violation": bool(violation),
        },
    )


def prove_reason_for(args, result):
    osm = float(_arg(args, "osm", 0.0))
    wc = float(_arg(args, "wc", 0.0))
    linear = _arg(args, "linear_km", None)
    diff = abs(osm - wc)
    violation = False

    allowed = {"axis_line", "bridge", "dock_lock", "tidal_flat", "stale_osm", "shadow"}
    if diff <= 0.03 + 1e-12:
        if result is not None:
            violation = True
    else:
        if result is None or result not in allowed:
            violation = True
        elif osm < 0.005 and wc >= 0.01:
            expected = "axis_line" if (float(linear or 0.0) >= 0.3) else "stale_osm"
            if result != expected:
                violation = True

    emit(
        "CAL.REASON",
        req=["REQ-0013"],
        detail={"called": True, "result": result, "violation": bool(violation)},
    )


def prove_confidence_for(args, result):
    osm = float(_arg(args, "osm", 0.0))
    wc = float(_arg(args, "wc", 0.0))
    ring_diff = float(_arg(args, "ring_diff", 0.0))
    reason = _arg(args, "reason", None)
    if abs(osm - wc) > 0.03 or reason is not None:
        expected = "low"
    elif abs(ring_diff) > 0.01:
        expected = "medium"
    else:
        expected = "high"
    violation = result != expected
    emit(
        "CAL.CONF",
        req=["REQ-0013"],
        detail={"called": True, "result": result, "violation": bool(violation)},
    )


def prove_choose(args, result):
    osm = float(_arg(args, "osm", 0.0))
    wc = float(_arg(args, "wc", 0.0))
    reason = _arg(args, "reason", None)

    blind = (osm < 0.005) or (osm < 0.25 * wc)
    replace = (
        wc >= 0.01
        and blind
        and abs(osm - wc) > 0.03
        and reason in {"axis_line", "stale_osm"}
    )
    target = round(wc, 4) if replace else round(osm, 4)
    try:
        got = float(result)
        violation = abs(got - target) > 1e-9
    except Exception:
        violation = True

    emit(
        "CAL.CHOOSE",
        req=["REQ-0013"],
        detail={"called": True, "result": result, "violation": bool(violation)},
    )


def prove_load_osm_file(args, result):
    path = str(_arg(args, "path", "") or "")
    count = len(result.get("elements") or []) if isinstance(result, dict) else 0
    emit(
        "CLI.LOAD_OSM",
        req=["REQ-0014"],
        detail={"gz": path.endswith(".gz"), "count": int(count)},
    )


def prove_cli_measure_water(args, result):
    from_payload = _arg(args, "payload", None) is not None
    water_items = []
    error = None
    if isinstance(result, dict):
        water_items = result.get("water") or []
        error = result.get("water_error")
    thames_ok = False
    for obj in water_items:
        if getattr(obj, "name", None) == "River Thames":
            nm = getattr(obj, "nearest_m", None)
            try:
                if nm is not None and 150.0 <= float(nm) <= 900.0:
                    thames_ok = True
                    break
            except Exception:
                pass
    emit(
        "CLI.MEASURE_WATER",
        req=["REQ-0014"],
        detail={
            "from_payload": bool(from_payload),
            "error_present": error is not None,
            "count": len(water_items),
            "thames_in_range": bool(thames_ok),
        },
    )


def prove_model_facing(args, result):
    facing = None
    why = ""
    if isinstance(result, tuple) and len(result) >= 2:
        facing = float(result[0])
        why = str(result[1])
    emit(
        "CLI.FACING",
        req=["REQ-0015"],
        detail={"facing": facing, "why_wu": "午" in why},
    )


def prove_merge_by_name(args, result):
    items = result if isinstance(result, list) else []
    uids = []
    violation = False
    for line in items:
        uid = getattr(line, "uid", None)
        uids.append(uid)
        if not uid:
            violation = True
        coords = getattr(line, "coords", None) or []
        if len(coords) < 2:
            violation = True
        try:
            if int(getattr(line, "ways", 0)) < 1:
                violation = True
        except Exception:
            violation = True
        share = getattr(line, "hidden_share", None)
        if share is not None:
            try:
                if not (0.0 <= float(share) <= 1.0):
                    violation = True
            except Exception:
                violation = True
    if len(uids) != len(set(uids)):
        violation = True
    emit(
        "WATER.MERGE",
        req=["REQ-0016"],
        detail={"called": True, "violation": bool(violation), "count": len(items)},
    )


PROVE = {
    "geosite.water:_query": prove_query,
    "geosite.water:_query_bbox": prove_query_bbox,
    "geosite.water:_ask": prove_ask,
    "geosite.water:_crossings_with_circle": prove_crossings_with_circle,
    "geosite.water:_coverage_m": prove_coverage_m,
    "geosite.water:clip_near": prove_clip_near,
    "geosite.water:clip_runs_near": prove_clip_runs_near,
    "geosite.water:_measure_waterbody": prove_measure_waterbody,
    "geosite.water:find_waterbody_links": prove_find_waterbody_links,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:measure_water": prove_measure_water,
    "geosite.water:_detect_loop": prove_detect_loop,
    "geosite.water:find_confluences": prove_find_confluences,
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:merge_by_name": prove_merge_by_name,
    "geosite.calibrate:reason_for": prove_reason_for,
    "geosite.calibrate:confidence_for": prove_confidence_for,
    "geosite.calibrate:choose": prove_choose,
    "geosite.cli:_load_osm_file": prove_load_osm_file,
    "geosite.cli:_measure_water": prove_cli_measure_water,
    "geosite.cli:_model_facing": prove_model_facing,
}
<<<FILE test_scenario.py
from __future__ import annotations

import json
import urllib.error

import numpy as np
from pyproj import Transformer

from geosite import water
from geosite.water import Feature, MergedLine


def test_probe_water_queries():
    water._query(51.5, -0.1, 8000)
    water._query_bbox(51.0, -0.2, 51.2, -0.1)


class _ProbeResponse:
    def __init__(self, payload: dict):
        self._raw = json.dumps(payload).encode("utf-8")

    def read(self):
        return self._raw

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


def test_probe_overpass_partial_empty(monkeypatch):
    def fake_urlopen(req, timeout=None, *a, **k):
        data = getattr(req, "data", b"") or b""
        if b"PROBE_NONEMPTY" in data:
            return _ProbeResponse({"elements": [{"type": "node", "id": 1}]})
        if b"PROBE_PARTIAL_EMPTY" in data:
            url = getattr(req, "full_url", "")
            if url == water.MIRRORS[0]:
                return _ProbeResponse({"elements": []})
            raise urllib.error.URLError("mirror down")
        raise urllib.error.URLError("unexpected probe query")

    monkeypatch.setattr(water.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(water.time, "sleep", lambda _s: None)

    try:
        water._ask("PROBE_NONEMPTY", retries=1)
    except Exception:
        pass

    try:
        water._ask("PROBE_PARTIAL_EMPTY", retries=1)
    except Exception:
        pass


def test_probe_circle_chord_and_clips():
    chord = np.array([[-3000.0, 0.0], [3000.0, 0.0]], dtype=float)
    water._crossings_with_circle(chord, 2345.0)
    water.clip_near(chord, 2346.0)
    water.clip_runs_near(chord, 2347.0)


def test_probe_coverage_long_chord():
    epsg = 32631
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site_xy = np.array(tr.transform(0.0, 0.0))
    water._coverage_m([(-0.2, 0.0), (0.2, 0.0)], site_xy, epsg, 2023.0)


def test_probe_waterbody_holes():
    outer = np.array(
        [[-100.0, -100.0], [100.0, -100.0], [100.0, 100.0], [-100.0, 100.0], [-100.0, -100.0]],
        dtype=float,
    )
    inner = np.array(
        [[-20.0, -20.0], [20.0, -20.0], [20.0, 20.0], [-20.0, 20.0], [-20.0, -20.0]],
        dtype=float,
    )
    feature = Feature(
        osm_id=9001,
        osm_type="way",
        name="PROBE_HOLE_POND",
        kind="lake",
        tags={},
        coords=[(0.0, 0.0), (0.0, 1.0), (1.0, 1.0), (0.0, 0.0)],
        closed=True,
        geom="area",
        holes=[[(-0.001, -0.001), (0.001, -0.001), (0.001, 0.001), (-0.001, 0.001)]],
    )
    water._measure_waterbody(
        feature,
        pts=outer,
        nearest_seg=0,
        nearest_m=100.0,
        hole_pts=[inner],
        offset_deg=0.0,
    )

    tr = Transformer.from_crs("EPSG:4326", "EPSG:32631", always_xy=True)
    site_xy = np.array(tr.transform(0.0, 0.0))
    outer_ll = [
        (-0.01, -0.01),
        (0.01, -0.01),
        (0.01, 0.01),
        (-0.01, 0.01),
        (-0.01, -0.01),
    ]
    inner_ll = [
        (-0.001, -0.001),
        (0.001, -0.001),
        (0.001, 0.001),
        (-0.001, 0.001),
        (-0.001, -0.001),
    ]
    area = MergedLine(
        key="probe-lake",
        name="PROBE_LAKE",
        kind="lake",
        coords=outer_ll,
        ways=1,
        hidden=False,
        hidden_share=0.0,
        uid="probe-lake#0",
        geom="area",
        holes=[inner_ll],
    )
    line = MergedLine(
        key="probe-river",
        name="PROBE_RIVER",
        kind="river",
        coords=[(0.02, 0.0), (0.0, 0.0)],
        ways=1,
        hidden=False,
        hidden_share=0.0,
        uid="probe-river#0",
        geom="line",
    )
    water.find_waterbody_links(
        [area, line],
        site_xy=site_xy,
        crs=32631,
        radius_m=8000.0,
    )


def test_probe_visible_river_outside_two_km_circle():
    epsg = 32631
    fwd = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    inv = Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
    site_xy = np.array(fwd.transform(0.0, 0.0))

    p1 = inv.transform(site_xy[0] + 3000.0, site_xy[1] - 500.0)
    p2 = inv.transform(site_xy[0] + 3000.0, site_xy[1] + 500.0)

    feature = MergedLine(
        key="probe-outside",
        name="PROBE_OUTSIDE",
        kind="river",
        coords=[p1, p2],
        ways=1,
        hidden=False,
        hidden_share=0.0,
        uid="probe-outside#0",
        geom="line",
    )
    water.measure_feature(
        feature,
        site_xy=site_xy,
        lat=0.0,
        lon=0.0,
        crs=epsg,
        grid=None,
        in_radius_m=2000.0,
        meso_radius_m=8000.0,
    )
<<<FILE bugs.json
{
  "REQ-0001#C1": "Круговой запрос _query не содержит way-фильтра landuse=reservoir|basin: такие замкнутые водоёмы не будут получены из OSM, хотя они перечислены в требованиях и поддерживаются разбором.",
  "REQ-0001#C3": "Плиточный запрос _query_bbox также не содержит way-фильтра landuse=reservoir|basin, поэтому плотный город теряет такие водоёмы.",
  "REQ-0002#C2": "_ask возвращает пустой payload, если хотя бы одно зеркало ответило пусто, а остальные упали с ошибкой; по требованию пустой ответ допустим только после пустого ответа всех зеркал.",
  "REQ-0003#C1": "_crossings_with_circle пропускает отрезок, у которого оба конца вне круга, даже если сам отрезок проходит через круг: проверка знаков (da-r)*(db-r)>0 отбрасывает такую хорду без анализа минимума расстояния.",
  "REQ-0004#C1": "_coverage_m учитывает целый отрезок, если его середина попала в круг, и не отсекает внешние части; для длинной хорды через круг длина внутри круга завышается до длины всего отрезка.",
  "REQ-0005#C1": "clip_near не находит часть отрезка внутри круга, если обе вершины снаружи: переходы проверяются только по флагам вершин, а не по пересечению отрезка с окружностью.",
  "REQ-0005#C2": "clip_runs_near также пропускает отрезок с обеими вершинами снаружи, хотя он проходит через круг; диапазон индексов не создаётся.",
  "REQ-0006#C1": "_measure_waterbody вычисляет site_inside только по внешнему кольцу и игнорирует hole_pts, поэтому участок внутри острова-дыры ошибочно считается лежащим в воде.",
  "REQ-0006#C3": "find_waterbody_links строит Polygon(ring) без дыр, поэтому конец русла внутри острова-дыры ошибочно засчитывается как вход в водоём.",
  "REQ-0007#C1": "Очистка in_mountain/out_mountain и причина «вне круга выборки» выполняются только внутри ветви in_m==out_m; если при length_2km_m=0 азимуты концов попали в разные горы, поля остаются заполненными и причина не пишется."
}
>>>

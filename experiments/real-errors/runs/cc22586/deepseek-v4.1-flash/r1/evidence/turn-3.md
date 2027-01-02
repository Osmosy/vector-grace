<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 52952, "completion_tokens": 22288, "total_tokens": 75240, "prompt_tokens_details": {"cached_tokens": 41216}, "completion_tokens_details": {"reasoning_tokens": 9110}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.01525685, "allowance": 0.00915411, "tokens": {"input": 11736, "output": 22288, "reasoning": 9110, "cache_read": 41216, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Скрытая вода распознаётся по tunnel=culvert, covered=yes/culvert, location=underground, а измеренный скрытый водоток имеет kind=culvert.",
    "source": "README.md, раздел «Вода», строка «Скрытая вода»; geosite.water.is_hidden",
    "claims": [
      {
        "id": "C1",
        "text": "Для каждого вызова is_hidden результат совпадает с независимой проверкой трёх признаков скрытой воды.",
        "expect": [
          {
            "match": {
              "event": "WATER.HIDDEN_CHECK",
              "detail.expected": true,
              "detail.match": true
            },
            "min": 1
          },
          {
            "none": {
              "event": "WATER.HIDDEN_CHECK",
              "detail.match": false
            }
          }
        ]
      },
      {
        "id": "C2",
        "text": "Если измеряемый объект скрыт, его kind равен culvert.",
        "expect": [
          {
            "match": {
              "event": "WATER.FEATURE.HIDDEN",
              "detail.hidden_expected": true,
              "detail.kind_ok": true
            },
            "min": 1
          },
          {
            "none": {
              "event": "WATER.FEATURE.HIDDEN",
              "detail.hidden_expected": true,
              "detail.kind_ok": false
            }
          }
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "Куски одной реки склеиваются по имени, если разрыв не больше 150 м; далёкие куски и разные имена остаются отдельными линиями, а число ways в каждой линии учитывает только вошедшие в неё куски.",
    "source": "README.md, раздел «Вода» — склейка линий по имени; geosite.water.merge_by_name и поле MergedLine.ways",
    "claims": [
      {
        "id": "C1",
        "text": "Суммарное число ways в результате merge_by_name равно числу участвующих входных линий, и каждая выходная линия содержит хотя бы один way.",
        "expect": [
          {
            "match": {
              "event": "WATER.MERGE",
              "detail.basic_ok": true
            },
            "min": 1
          },
          {
            "none": {
              "event": "WATER.MERGE",
              "detail.basic_ok": false
            }
          }
        ]
      },
      {
        "id": "C2",
        "text": "Для группы одноимённых линий одного вида число выходных линий равно числу связных компонент по разрывам до 150 м.",
        "expect": [
          {
            "match": {
              "event": "WATER.MERGE",
              "detail.contiguous_eval": true,
              "detail.contiguous_ok": true
            },
            "min": 1
          },
          {
            "none": {
              "event": "WATER.MERGE",
              "detail.contiguous_eval": true,
              "detail.contiguous_ok": false
            }
          }
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "Излучина измеряется отношением длины по руслу к разрыву при разнесении по длине не менее 1,5 км; петлёй она считается только при ratio >= 3 и нахождении участка внутри контура, иначе результат не является петлёй.",
    "source": "README.md, таблица воды — «Петля или изгиб», «Излучина»; geosite.water._detect_loop и measure_feature",
    "claims": [
      {
        "id": "C1",
        "text": "В возвращённой излучине ratio совместим с along_m / gap_m с учётом округления полей, а along_m не меньше заданного apart_m.",
        "expect": [
          {
            "match": {
              "event": "WATER.LOOP_RAW",
              "detail.ratio_consistent": true,
              "detail.apart_ok": true
            },
            "min": 1
          },
          {
            "none": {
              "event": "WATER.LOOP_RAW",
              "detail.ratio_consistent": false
            }
          },
          {
            "none": {
              "event": "WATER.LOOP_RAW",
              "detail.apart_ok": false
            }
          }
        ]
      },
      {
        "id": "C2",
        "text": "Если в измерении появилась петля, у неё ratio >= 3, site_inside=true и bend_kind=loop; при отсутствии петли bend_kind не может быть loop.",
        "expect": [
          {
            "match": {
              "event": "WATER.FEATURE.LOOP",
              "detail.loop_present": true,
              "detail.loop_rule_ok": true
            },
            "min": 1
          },
          {
            "none": {
              "event": "WATER.FEATURE.LOOP",
              "detail.loop_rule_ok": false
            }
          }
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "Водные врата считают ширину до подъёма на 20 м с пределом 3 км на сторону, берут максимум высоты борта до конца профиля, enclosure=(left+right)/width, closure_index=enclosure/(1+enclosure), при двух упёршихся сторонах дают null/flat_valley, а уверенность определяется упором и enclosure.",
    "source": "docs/calc/water_mouth.md; README.md, строка «Водные врата»",
    "claims": [
      {
        "id": "C1",
        "text": "Для непустого результата водных врат enclosure и closure_index согласованы с высотами бортов, шириной и формулой enclosure/(1+enclosure).",
        "expect": [
          {
            "match": {
              "event": "WATER.MOUTH",
              "detail.formula_ok": true
            },
            "min": 1
          },
          {
            "none": {
              "event": "WATER.MOUTH",
              "detail.formula_ok": false
            }
          }
        ]
      },
      {
        "id": "C2",
        "text": "Если обе стороны упёрлись в предел, closure_index равен null, а closure_reason равен flat_valley.",
        "expect": [
          {
            "match": {
              "event": "WATER.MOUTH",
              "detail.is_flat_case": true,
              "detail.flat_ok": true
            },
            "min": 1
          },
          {
            "none": {
              "event": "WATER.MOUTH",
              "detail.is_flat_case": true,
              "detail.flat_ok": false
            }
          }
        ]
      },
      {
        "id": "C3",
        "text": "closure_confidence равен low при любом упоре или enclosure < 0.05, high при enclosure >= 0.2 без упора, иначе medium.",
        "expect": [
          {
            "match": {
              "event": "WATER.MOUTH",
              "detail.confidence_ok": true
            },
            "min": 1
          },
          {
            "none": {
              "event": "WATER.MOUTH",
              "detail.confidence_ok": false
            }
          }
        ]
      },
      {
        "id": "C4",
        "text": "Флаг width_capped истинен тогда и только тогда, когда хотя бы одна сторона упёрлась в предел.",
        "expect": [
          {
            "match": {
              "event": "WATER.MOUTH",
              "detail.cap_flag_ok": true
            },
            "min": 1
          },
          {
            "none": {
              "event": "WATER.MOUTH",
              "detail.cap_flag_ok": false
            }
          }
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "Видимость ухода воды — это прямая видимость по рельефу из точки участка с глазом 2 м; при наличии водных врат и конечных высот участка и выхода результат должен быть булевым, а не отсутствующим.",
    "source": "README.md, таблица воды — «Видимость ухода воды»; geosite.water._line_of_sight и measure_feature.outflow_visible",
    "claims": [
      {
        "id": "C1",
        "text": "Если water_mouth построен и точка участка лежит в сетке DEM, outflow_visible не может быть None.",
        "expect": [
          {
            "match": {
              "event": "WATER.FEATURE.VISIBILITY",
              "detail.visibility_expected_bool": true
            },
            "min": 1
          },
          {
            "none": {
              "event": "WATER.FEATURE.VISIBILITY",
              "detail.visibility_expected_bool": true,
              "detail.visibility_is_bool": false
            }
          }
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "Направление течения имеет выбранное значение, номер правила и уверенность; приливная река без явного тега направления решается правилом 2 по OSM; flow_agree показывает согласие DEM-направления и направления OSM для данного водотока.",
    "source": "README.md, таблица воды — «Направление течения»; смысл полей WaterMetrics flow_dem_dir, flow_osm_dir, flow_agree, flow_rule, flow_confidence",
    "claims": [
      {
        "id": "C1",
        "text": "Если direction течения выбран, записаны flow_rule и flow_confidence; confidence присутствует всегда.",
        "expect": [
          {
            "match": {
              "event": "WATER.FEATURE.FLOW",
              "detail.chosen_fields_ok": true
            },
            "min": 1
          },
          {
            "none": {
              "event": "WATER.FEATURE.FLOW",
              "detail.chosen_fields_ok": false
            }
          }
        ]
      },
      {
        "id": "C2",
        "text": "Для приливной реки без явного направления выбирается правило 2, уверенность medium и направление OSM.",
        "expect": [
          {
            "match": {
              "event": "WATER.FEATURE.FLOW",
              "detail.tidal_case": true,
              "detail.tidal_rule_ok": true
            },
            "min": 1
          },
          {
            "none": {
              "event": "WATER.FEATURE.FLOW",
              "detail.tidal_case": true,
              "detail.tidal_rule_ok": false
            }
          }
        ]
      },
      {
        "id": "C3",
        "text": "В итоговых объектах measure_water при наличии обоих направлений flow_agree равно результату сравнения flow_dem_dir и flow_osm_dir именно этого объекта.",
        "expect": [
          {
            "match": {
              "event": "WATER.FLOW_AGREE",
              "detail.pair_defined": true,
              "detail.consistent": true
            },
            "min": 1
          },
          {
            "none": {
              "event": "WATER.FLOW_AGREE",
              "detail.pair_defined": true,
              "detail.consistent": false
            }
          }
        ]
      }
    ]
  },
  "REQ-0007": {
    "text": "У канала и трубы течения нет: kind из canal/culvert/lake/sea/dock получает правило 0, flow_chosen=null и высокую уверенность.",
    "source": "geosite.water.measure_feature — ветка выбора направления; README.md про culvert и течение",
    "claims": [
      {
        "id": "C1",
        "text": "Для водотока без течения flow_rule=0, flow_chosen отсутствует, flow_confidence=high.",
        "expect": [
          {
            "match": {
              "event": "WATER.FEATURE.FLOW",
              "detail.no_flow_case": true,
              "detail.no_flow_rule_ok": true
            },
            "min": 1
          },
          {
            "none": {
              "event": "WATER.FEATURE.FLOW",
              "detail.no_flow_case": true,
              "detail.no_flow_rule_ok": false
            }
          }
        ]
      }
    ]
  },
  "REQ-0008": {
    "text": "Слияния водотоков записываются с расстоянием, горой и видом, сортируются по расстоянию, ограничиваются максимумом на линию и не содержат дублей одной точки слияния одной пары.",
    "source": "README.md, строка «Слияния»; geosite.water.find_confluences",
    "claims": [
      {
        "id": "C1",
        "text": "Результаты поиска слияний имеют корректные поля, сортировку, лимит и число записей на пару, совпадающее с независимым расчётом точек слияния после пространственного схлопывания в пределах merge_m.",
        "expect": [
          {
            "match": {
              "event": "WATER.CONFLUENCES",
              "detail.total_entries": {
                "gt": 0
              },
              "detail.all_ok": true
            },
            "min": 1
          },
          {
            "none": {
              "event": "WATER.CONFLUENCES",
              "detail.all_ok": false
            }
          }
        ]
      }
    ]
  },
  "REQ-0009": {
    "text": "site_between_branches сообщает, стоит ли участок между двумя ветвями русла, и при истинном ответе указывает пару секторов.",
    "source": "README.md, таблица воды — «Излучина»; geosite.water.site_between_branches",
    "claims": [
      {
        "id": "C1",
        "text": "Флаг between_branches согласован с наличием pair_deg.",
        "expect": [
          {
            "match": {
              "event": "WATER.BETWEEN",
              "detail.consistent": true
            },
            "min": 1
          },
          {
            "none": {
              "event": "WATER.BETWEEN",
              "detail.consistent": false
            }
          }
        ]
      }
    ]
  },
  "REQ-0010": {
    "text": "validate проверяет 12 инвариантов пакета, в частности I-04 (запрет closure_index при двух упёршихся сторонах) и I-05 (петля допустима только при ratio >= 3 и site_inside=true), сообщая код нарушения.",
    "source": "README.md, раздел «Защита от неверных расчётов»; geosite.validate.CODES и geosite.validate.validate",
    "claims": [
      {
        "id": "C1",
        "text": "Если capped_sides >= 2 и при этом closure_index задан, validate сообщает I-04 независимо от значения флага width_capped.",
        "expect": [
          {
            "match": {
              "event": "VALIDATE.INVARIANT",
              "detail.i04_expected": true,
              "detail.i04_missing": false
            },
            "min": 1
          },
          {
            "none": {
              "event": "VALIDATE.INVARIANT",
              "detail.i04_expected": true,
              "detail.i04_missing": true
            }
          }
        ]
      },
      {
        "id": "C2",
        "text": "Если в пакете есть loop с ratio < 3, без ratio или с site_inside не true, validate сообщает I-05.",
        "expect": [
          {
            "match": {
              "event": "VALIDATE.INVARIANT",
              "detail.i05_expected": true,
              "detail.i05_missing": false
            },
            "min": 1
          },
          {
            "none": {
              "event": "VALIDATE.INVARIANT",
              "detail.i05_expected": true,
              "detail.i05_missing": true
            }
          }
        ]
      }
    ]
  }
}
<<<FILE provers.py
from __future__ import annotations

import math

import numpy as np

from probe import emit


_MERGE_KINDS = {"river", "stream", "canal", "lake", "sea", "dock"}
_NO_FLOW_KINDS = {"canal", "culvert", "lake", "sea", "dock"}
_CONFLUENCE_KINDS = {"river", "stream", "canal"}


def _get(args, name, pos=None, default=None):
    if isinstance(args, dict):
        if name in args:
            return args[name]
        if pos is not None:
            if pos in args:
                return args[pos]
            if str(pos) in args:
                return args[str(pos)]
        return default
    if isinstance(args, (list, tuple)) and pos is not None and 0 <= pos < len(args):
        return args[pos]
    return default


def _v(obj, name, default=None):
    if obj is None:
        return default
    if isinstance(obj, dict):
        return obj.get(name, default)
    return getattr(obj, name, default)


def _finite(value):
    try:
        return math.isfinite(float(value))
    except Exception:
        return False


def _hidden_expected(tags):
    if not isinstance(tags, dict):
        return False
    tunnel = str(tags.get("tunnel") or "").strip().lower()
    covered = str(tags.get("covered") or "").strip().lower()
    location = str(tags.get("location") or "").strip().lower()
    return tunnel == "culvert" or covered in {"yes", "culvert"} or location == "underground"


def _haversine_m(a, b):
    lon1, lat1 = float(a[0]), float(a[1])
    lon2, lat2 = float(b[0]), float(b[1])
    r = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lon2 - lon1)
    h = math.sin(dp / 2.0) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2.0) ** 2
    return 2.0 * r * math.asin(min(1.0, math.sqrt(h)))


def prove_is_hidden(args, result):
    tags = _get(args, "tags", 0, {}) or {}
    expected = _hidden_expected(tags)
    actual = bool(result)
    emit(
        "WATER.HIDDEN_CHECK",
        req=["REQ-0001"],
        detail={
            "expected": expected,
            "actual": actual,
            "match": actual == expected,
        },
    )


def _components_count(features, max_gap_m):
    n = len(features)
    endpoints = []
    for feat in features:
        coords = _v(feat, "coords", []) or []
        if len(coords) < 2:
            endpoints.append(None)
        else:
            endpoints.append((coords[0], coords[-1]))

    adj = [set() for _ in range(n)]
    for i in range(n):
        if endpoints[i] is None:
            continue
        for j in range(i + 1, n):
            if endpoints[j] is None:
                continue
            try:
                best = min(
                    _haversine_m(pi, pj)
                    for pi in endpoints[i]
                    for pj in endpoints[j]
                )
            except Exception:
                continue
            if best <= max_gap_m:
                adj[i].add(j)
                adj[j].add(i)

    seen = set()
    components = 0
    for i in range(n):
        if i in seen:
            continue
        components += 1
        stack = [i]
        seen.add(i)
        while stack:
            cur = stack.pop()
            for nxt in adj[cur]:
                if nxt not in seen:
                    seen.add(nxt)
                    stack.append(nxt)
    return components


def prove_merge_by_name(args, result):
    features = _get(args, "features", 0, []) or []
    if not isinstance(features, (list, tuple)):
        features = list(features)

    merged = list(result or [])
    max_gap = _get(args, "max_gap_m", None, 150.0)
    try:
        max_gap = float(max_gap)
    except Exception:
        max_gap = 150.0

    eligible = [f for f in features if _v(f, "kind") in _MERGE_KINDS]
    ways_total = 0
    coords_ok = True
    positive_ways = True
    for line in merged:
        try:
            ways_val = int(_v(line, "ways", 0) or 0)
        except Exception:
            ways_val = 0
        ways_total += ways_val
        if ways_val < 1:
            positive_ways = False
        if len(_v(line, "coords", []) or []) < 2:
            coords_ok = False

    basic_ok = bool(
        ways_total == len(eligible)
        and coords_ok
        and positive_ways
    )

    contiguous_eval = False
    contiguous_ok = True
    expected_count = None
    if len(eligible) >= 2:
        names = [_v(f, "name") for f in eligible]
        kinds = [_v(f, "kind") for f in eligible]
        named = all(name not in (None, "") for name in names)
        if named and len(set(names)) == 1 and len(set(kinds)) == 1:
            expected_count = _components_count(eligible, max_gap)
            contiguous_eval = True
            contiguous_ok = len(merged) == expected_count

    emit(
        "WATER.MERGE",
        req=["REQ-0002"],
        detail={
            "input_count": len(eligible),
            "output_count": len(merged),
            "ways_total": ways_total,
            "basic_ok": basic_ok,
            "contiguous_eval": contiguous_eval,
            "contiguous_ok": bool(contiguous_ok),
            "expected_count": expected_count,
        },
    )


def _ratio_compatible_with_rounded_fields(along_m, gap_m, ratio):
    """Поля along_m/gap_m округлены до 0.1, ratio — до 0.01."""
    try:
        along = float(along_m)
        gap = float(gap_m)
        reported = float(ratio)
    except Exception:
        return False
    if not all(math.isfinite(v) for v in (along, gap, reported)):
        return False
    if gap <= 0.0:
        return False

    along_lo = max(0.0, along - 0.05)
    along_hi = along + 0.05
    gap_lo = gap - 0.05
    gap_hi = gap + 0.05
    if gap_lo <= 1e-9:
        return False

    ratio_lo = along_lo / gap_hi
    ratio_hi = along_hi / gap_lo
    eps = 0.0051
    return (ratio_lo - eps) <= reported <= (ratio_hi + eps)


def prove_detect_loop(args, result):
    if not isinstance(result, dict):
        return
    gap = _v(result, "gap_m", None)
    along = _v(result, "along_m", None)
    ratio = _v(result, "ratio", None)
    apart = _get(args, "apart_m", None, 1500.0)
    try:
        apart = float(apart)
    except Exception:
        apart = 1500.0

    ratio_consistent = _ratio_compatible_with_rounded_fields(along, gap, ratio)
    apart_ok = False
    try:
        apart_ok = float(along) >= apart - 0.05 - 1e-9
    except Exception:
        apart_ok = False

    emit(
        "WATER.LOOP_RAW",
        req=["REQ-0003"],
        detail={
            "found": True,
            "ratio_consistent": bool(ratio_consistent),
            "apart_ok": bool(apart_ok),
            "gap_m": gap,
            "along_m": along,
            "ratio": ratio,
            "site_inside": _v(result, "site_inside"),
        },
    )


def prove_water_mouth(args, result):
    if not isinstance(result, dict):
        return

    capped = 0
    try:
        capped = int(result.get("capped_sides") or 0)
    except Exception:
        capped = 0

    width_capped = bool(result.get("width_capped"))
    cap_flag_ok = width_capped == (capped > 0)

    width = 0.0
    left = 0.0
    right = 0.0
    try:
        width = float(result.get("width_m") or 0.0)
        left = float(result.get("left_hill_m") or 0.0)
        right = float(result.get("right_hill_m") or 0.0)
    except Exception:
        pass

    encl_raw = result.get("enclosure")
    closure_raw = result.get("closure_index")
    reason = result.get("closure_reason")
    conf = result.get("closure_confidence")

    encl = None
    closure = None
    if encl_raw is not None:
        try:
            encl = float(encl_raw)
        except Exception:
            encl = None
    if closure_raw is not None:
        try:
            closure = float(closure_raw)
        except Exception:
            closure = None

    is_flat_case = capped >= 2
    flat_ok = (not is_flat_case) or (closure is None and reason == "flat_valley")

    formula_ok = True
    if closure is not None:
        if encl is None:
            formula_ok = False
        else:
            expected_closure = encl / (1.0 + encl)
            if abs(closure - expected_closure) > 0.0025:
                formula_ok = False
            if not (0.0 <= closure <= 1.0):
                formula_ok = False

    if encl is not None:
        if width <= 0.0:
            formula_ok = False
        else:
            expected_enclosure = (left + right) / width
            if abs(encl - expected_enclosure) > 0.02:
                formula_ok = False
        if encl < 0.0:
            formula_ok = False

    if capped > 0 or (encl is not None and encl < 0.05):
        expected_conf = "low"
    elif encl is not None and encl >= 0.2:
        expected_conf = "high"
    else:
        expected_conf = "medium"
    confidence_ok = conf == expected_conf

    emit(
        "WATER.MOUTH",
        req=["REQ-0004"],
        detail={
            "capped_sides": capped,
            "width_capped": width_capped,
            "cap_flag_ok": bool(cap_flag_ok),
            "is_flat_case": bool(is_flat_case),
            "flat_ok": bool(flat_ok),
            "formula_ok": bool(formula_ok),
            "confidence_ok": bool(confidence_ok),
            "closure_confidence": conf,
            "enclosure": encl_raw,
            "closure_index": closure_raw,
        },
    )


def _grid_value(grid, x, y):
    try:
        return grid.point_value(float(x), float(y))
    except Exception:
        return float("nan")


def prove_measure_feature(args, result):
    if result is None:
        return

    feature = _get(args, "feature", 0, None)
    grid = _get(args, "grid", None, None)
    site_xy = _get(args, "site_xy", None, None)

    tags = _v(feature, "tags", None)
    hidden_expected = bool(_v(feature, "hidden", False)) or _hidden_expected(tags)
    if hidden_expected:
        kind = _v(result, "kind")
        emit(
            "WATER.FEATURE.HIDDEN",
            req=["REQ-0001"],
            detail={
                "hidden_expected": True,
                "kind": kind,
                "kind_ok": kind == "culvert",
            },
        )

    loop = _v(result, "loop")
    bend_kind = _v(result, "bend_kind")
    loop_rule_ok = True
    if loop is not None:
        ratio = _v(loop, "ratio")
        inside = _v(loop, "site_inside")
        try:
            ratio_ok = ratio is not None and float(ratio) >= 3.0
        except Exception:
            ratio_ok = False
        loop_rule_ok = bool(ratio_ok and inside is True and bend_kind == "loop")
    if bend_kind == "loop" and loop is None:
        loop_rule_ok = False
    emit(
        "WATER.FEATURE.LOOP",
        req=["REQ-0003"],
        detail={
            "loop_present": loop is not None,
            "bend_kind": bend_kind,
            "loop_rule_ok": bool(loop_rule_ok),
        },
    )

    kind = _v(result, "kind")
    flow_chosen = _v(result, "flow_chosen")
    flow_rule = _v(result, "flow_rule")
    flow_conf = _v(result, "flow_confidence")
    flow_osm = _v(result, "flow_osm_dir")
    tidal_val = _v(result, "tidal")

    chosen_fields_ok = (flow_conf is not None) and (flow_chosen is None or flow_rule is not None)

    explicit = False
    if isinstance(tags, dict):
        direction = str(tags.get("direction") or "").lower()
        oneway = tags.get("oneway")
        explicit = direction in {"up", "down", "forward", "backward"} or bool(oneway)

    tidal_case = bool(
        tidal_val is True
        and kind not in _NO_FLOW_KINDS
        and not explicit
    )
    tidal_rule_ok = True
    if tidal_case:
        tidal_rule_ok = bool(
            flow_rule == 2
            and flow_conf == "medium"
            and flow_osm is not None
            and flow_chosen == flow_osm
        )

    no_flow_case = kind in _NO_FLOW_KINDS
    no_flow_rule_ok = True
    if no_flow_case:
        no_flow_rule_ok = bool(
            flow_rule == 0
            and flow_chosen is None
            and flow_conf == "high"
        )

    emit(
        "WATER.FEATURE.FLOW",
        req=["REQ-0006", "REQ-0007"],
        detail={
            "chosen_fields_ok": bool(chosen_fields_ok),
            "tidal_case": bool(tidal_case),
            "tidal_rule_ok": bool(tidal_rule_ok),
            "no_flow_case": bool(no_flow_case),
            "no_flow_rule_ok": bool(no_flow_rule_ok),
            "flow_rule": flow_rule,
            "flow_confidence": flow_conf,
            "flow_chosen": flow_chosen,
            "flow_osm_dir": flow_osm,
        },
    )

    mouth = _v(result, "water_mouth")
    visible = _v(result, "outflow_visible")
    site_finite = False
    if grid is not None and site_xy is not None:
        try:
            sx = float(site_xy[0])
            sy = float(site_xy[1])
            site_finite = _finite(_grid_value(grid, sx, sy))
        except Exception:
            site_finite = False

    expected_bool = bool(mouth is not None and grid is not None and site_finite)
    visibility_is_bool = isinstance(visible, bool)
    emit(
        "WATER.FEATURE.VISIBILITY",
        req=["REQ-0005"],
        detail={
            "mouth_present": mouth is not None,
            "grid_present": grid is not None,
            "site_finite": bool(site_finite),
            "visibility_expected_bool": expected_bool,
            "visibility_is_bool": bool(visibility_is_bool),
            "outflow_visible_is_none": visible is None,
        },
    )


def prove_measure_water(args, result):
    metrics = result or []
    if not isinstance(metrics, (list, tuple)):
        metrics = list(metrics)
    for metric in metrics:
        dem = _v(metric, "flow_dem_dir")
        osm = _v(metric, "flow_osm_dir")
        if dem is None or osm is None:
            continue
        expected = bool(dem == osm)
        actual = _v(metric, "flow_agree")
        consistent = isinstance(actual, bool) and actual == expected
        emit(
            "WATER.FLOW_AGREE",
            req=["REQ-0006"],
            detail={
                "pair_defined": True,
                "expected": expected,
                "actual": actual,
                "consistent": bool(consistent),
                "name": _v(metric, "name"),
            },
        )


def _confluence_line_key(feat, idx):
    key = _v(feat, "key", None)
    if key:
        return str(key)
    osm_type = _v(feat, "osm_type", "?")
    osm_id = _v(feat, "osm_id", 0)
    return f"osm-{osm_type}-{osm_id}-{idx}"


def _to_local_xy(coords, epsg, site_xy):
    from pyproj import Transformer

    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    lons = [float(c[0]) for c in coords]
    lats = [float(c[1]) for c in coords]
    xs, ys = tr.transform(lons, lats)
    arr = np.column_stack([np.asarray(xs, dtype=float), np.asarray(ys, dtype=float)])
    return arr - np.asarray(site_xy, dtype=float)


def _bbox_of(pts):
    return (
        float(pts[:, 0].min()),
        float(pts[:, 0].max()),
        float(pts[:, 1].min()),
        float(pts[:, 1].max()),
    )


def _bboxes_near(a, b, pad):
    return not (
        a[1] + pad < b[0]
        or b[1] + pad < a[0]
        or a[3] + pad < b[2]
        or b[3] + pad < a[2]
    )


def _segment_intersection(p, q, r, s):
    rv = q - p
    sv = s - r
    denom = rv[0] * sv[1] - rv[1] * sv[0]
    if abs(denom) < 1e-12:
        return None
    qp = r - p
    t = (qp[0] * sv[1] - qp[1] * sv[0]) / denom
    u = (qp[0] * rv[1] - qp[1] * rv[0]) / denom
    if 0.0 <= t <= 1.0 and 0.0 <= u <= 1.0:
        return p + rv * t
    return None


def _independent_confluence_entries(features, *, site_xy, epsg, radius_m, merge_m, max_per_line):
    """Независимый пересчёт точек слияний по исходным геометриям.

    Возвращает для каждой линии список (other_key, округлённая дистанция) после
    пространственного схлопывания точек в пределах merge_m, сортировки и лимита.
    """
    lines = {}
    for idx, feat in enumerate(features):
        if _v(feat, "kind") in _CONFLUENCE_KINDS:
            coords = _v(feat, "coords", []) or []
            if len(coords) > 1:
                key = _confluence_line_key(feat, idx)
                lines[key] = _to_local_xy(coords, epsg, site_xy)

    boxes = {key: _bbox_of(pts) for key, pts in lines.items()}
    collected = {key: [] for key in lines}
    keys = list(lines)

    for i in range(len(keys)):
        for j in range(i + 1, len(keys)):
            a_key, b_key = keys[i], keys[j]
            if not _bboxes_near(boxes[a_key], boxes[b_key], 1.0):
                continue

            a, b = lines[a_key], lines[b_key]
            hits = []
            for p, q in zip(a[:-1], a[1:]):
                for r, s in zip(b[:-1], b[1:]):
                    hit = _segment_intersection(p, q, r, s)
                    if hit is not None:
                        hits.append(hit)

            for pa in (a[0], a[-1]):
                for pb in (b[0], b[-1]):
                    if float(np.hypot(*(pa - pb))) <= 0.5:
                        hits.append((pa + pb) / 2.0)

            if not hits:
                continue

            clusters = []
            for hit in hits:
                for cluster in clusters:
                    if float(np.hypot(*(cluster[0] - hit))) <= merge_m:
                        cluster.append(hit)
                        break
                else:
                    clusters.append([hit])

            for cluster in clusters:
                point = np.mean(np.array(cluster), axis=0)
                dist = float(np.hypot(*point))
                if dist > radius_m:
                    continue
                dist_rounded = round(dist, 1)
                collected[a_key].append((b_key, dist_rounded))
                collected[b_key].append((a_key, dist_rounded))

    for key, items in collected.items():
        items.sort(key=lambda pair: pair[1])
        collected[key] = items[:max_per_line]
    return collected


def prove_find_confluences(args, result):
    if not isinstance(result, dict):
        return

    features = _get(args, "features", 0, []) or []
    if not isinstance(features, (list, tuple)):
        features = list(features)
    site_xy = _get(args, "site_xy", None, None)
    epsg = _get(args, "epsg", None, None)
    radius_m = _get(args, "radius_m", None, 8000.0)
    merge_m = _get(args, "merge_m", None, 50.0)
    max_per = _get(args, "max_per_line", None, 5)

    try:
        radius_m = float(radius_m)
    except Exception:
        radius_m = 8000.0
    try:
        merge_m = float(merge_m)
    except Exception:
        merge_m = 50.0
    try:
        max_per = int(max_per)
    except Exception:
        max_per = 5

    shape_ok = True
    sorted_ok = True
    cap_ok = True
    dedup_ok = True
    coverage_ok = True
    total_entries = 0

    expected = {}
    try:
        if site_xy is not None and epsg is not None:
            expected = _independent_confluence_entries(
                features,
                site_xy=site_xy,
                epsg=epsg,
                radius_m=radius_m,
                merge_m=merge_m,
                max_per_line=max_per,
            )
    except Exception:
        expected = {}

    for items in result.values():
        if not isinstance(items, (list, tuple)):
            shape_ok = False
            continue
        items = list(items)
        total_entries += len(items)
        if len(items) > max_per:
            cap_ok = False

        prev_dist = None
        for item in items:
            if not isinstance(item, dict):
                shape_ok = False
                continue
            if not all(key in item for key in ("with", "dist_m", "mountain", "kind")):
                shape_ok = False
            if not isinstance(item.get("mountain"), str) or not item.get("mountain"):
                shape_ok = False
            if not isinstance(item.get("kind"), str) or not item.get("kind"):
                shape_ok = False
            try:
                dist = float(item.get("dist_m"))
            except Exception:
                shape_ok = False
                continue
            if not math.isfinite(dist) or dist < 0.0:
                shape_ok = False
            if prev_dist is not None and dist + 1e-9 < prev_dist:
                sorted_ok = False
            prev_dist = dist

    if expected:
        all_keys = set(expected) | set(result)
        for key in all_keys:
            actual_items = list(result.get(key) or [])
            expected_items = list(expected.get(key) or [])
            used = [False] * len(expected_items)

            for item in actual_items:
                if not isinstance(item, dict):
                    shape_ok = False
                    continue
                try:
                    other = str(item.get("with"))
                    dist = float(item.get("dist_m"))
                except Exception:
                    shape_ok = False
                    continue

                match_index = -1
                for idx_exp, (exp_other, exp_dist) in enumerate(expected_items):
                    if used[idx_exp] or str(exp_other) != other:
                        continue
                    if abs(float(exp_dist) - dist) <= 0.11:
                        match_index = idx_exp
                        break

                if match_index < 0:
                    same_other_expected = any(
                        not used[idx_exp] and str(exp_other) == other
                        for idx_exp, (exp_other, _) in enumerate(expected_items)
                    )
                    same_other_actual = sum(
                        1 for other_item in actual_items
                        if isinstance(other_item, dict)
                        and str(other_item.get("with")) == other
                    )
                    same_other_exp_total = sum(
                        1 for exp_other, _ in expected_items
                        if str(exp_other) == other
                    )
                    if same_other_actual > same_other_exp_total or same_other_expected:
                        dedup_ok = False
                    else:
                        shape_ok = False
                else:
                    used[match_index] = True

            if not all(used):
                coverage_ok = False

    all_ok = bool(shape_ok and sorted_ok and cap_ok and dedup_ok and coverage_ok)
    emit(
        "WATER.CONFLUENCES",
        req=["REQ-0008"],
        detail={
            "shape_ok": bool(shape_ok),
            "sorted_ok": bool(sorted_ok),
            "cap_ok": bool(cap_ok),
            "dedup_ok": bool(dedup_ok),
            "coverage_ok": bool(coverage_ok),
            "all_ok": bool(all_ok),
            "total_entries": total_entries,
        },
    )


def prove_site_between(args, result):
    if not isinstance(result, dict):
        return
    between = bool(result.get("between_branches"))
    pair = result.get("pair_deg")
    consistent = between == (pair is not None)
    emit(
        "WATER.BETWEEN",
        req=["REQ-0009"],
        detail={
            "between": between,
            "pair_present": pair is not None,
            "consistent": bool(consistent),
        },
    )


def _as_float(value):
    if isinstance(value, bool) or value is None:
        return None
    try:
        return float(value)
    except Exception:
        return None


def prove_validate(args, result):
    pack = _get(args, "pack", 0, {}) or {}
    violations = list(result or [])
    codes = set()
    for item in violations:
        if isinstance(item, dict) and item.get("code") is not None:
            codes.add(str(item.get("code")))

    i04_expected = False
    i04_missing = False
    i05_expected = False
    i05_missing = False

    waters = pack.get("water") if isinstance(pack, dict) else None
    if isinstance(waters, list):
        for water in waters:
            if not isinstance(water, dict):
                continue

            mouth = water.get("water_mouth")
            if isinstance(mouth, dict):
                capped = _as_float(mouth.get("capped_sides"))
                closure = mouth.get("closure_index")
                if capped is not None and capped >= 2.0 and closure is not None:
                    i04_expected = True
                    if "I-04" not in codes:
                        i04_missing = True

            loop = water.get("loop")
            if isinstance(loop, dict):
                ratio = _as_float(loop.get("ratio"))
                bad = ratio is None or ratio < 3.0 or loop.get("site_inside") is not True
                if bad:
                    i05_expected = True
                    if "I-05" not in codes:
                        i05_missing = True

    emit(
        "VALIDATE.INVARIANT",
        req=["REQ-0010"],
        detail={
            "violation_count": len(violations),
            "violation_codes": sorted(codes),
            "i04_expected": bool(i04_expected),
            "i04_missing": bool(i04_missing),
            "i05_expected": bool(i05_expected),
            "i05_missing": bool(i05_missing),
        },
    )


PROVE = {
    "geosite.water:is_hidden": prove_is_hidden,
    "geosite.water:merge_by_name": prove_merge_by_name,
    "geosite.water:_detect_loop": prove_detect_loop,
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:measure_water": prove_measure_water,
    "geosite.water:find_confluences": prove_find_confluences,
    "geosite.water:site_between_branches": prove_site_between,
    "geosite.validate:validate": prove_validate,
}
<<<FILE test_scenario.py
from __future__ import annotations

import numpy as np
from affine import Affine
from pyproj import Transformer

from geosite import geo, validate, water
from geosite.dem import DemGrid
from geosite.water import Feature


def _transformers(lat, lon):
    epsg = geo.utm_epsg(lat, lon)
    forward = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    inverse = Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
    sx, sy = forward.transform(lon, lat)
    return epsg, np.array([sx, sy], dtype=float), inverse


def _coords(inverse, site_xy, dx, dy):
    xs = site_xy[0] + np.asarray(dx, dtype=float)
    ys = site_xy[1] + np.asarray(dy, dtype=float)
    lons, lats = inverse.transform(xs, ys)
    return [(float(lon), float(lat)) for lon, lat in zip(lons, lats)]


def _grid_around(site_xy, epsg, *, half_m, res=100.0, slope_per_m=0.0):
    n = int(round((2.0 * float(half_m)) / float(res))) + 1
    x0 = float(site_xy[0]) - float(half_m)
    y0 = float(site_xy[1]) - float(half_m)
    y_top = y0 + n * float(res)
    xs = x0 + (np.arange(n) + 0.5) * float(res)
    row = 100.0 + float(slope_per_m) * (xs - float(site_xy[0]))
    data = np.tile(row.astype("float32"), (n, 1))
    transform = Affine(float(res), 0.0, x0, 0.0, -float(res), y_top)
    return DemGrid(data, transform, f"EPSG:{epsg}", float(res))


def _way(osm_id, name, inverse, xs, ys):
    lons, lats = inverse.transform(xs, ys)
    geometry = [{"lon": float(lon), "lat": float(lat)} for lon, lat in zip(lons, lats)]
    return {
        "type": "way",
        "id": int(osm_id),
        "tags": {"waterway": "river", "name": name},
        "geometry": geometry,
    }


def test_scenario_visibility_and_tidal_rule():
    lat, lon = 51.5, -0.1
    epsg, site_xy, inverse = _transformers(lat, lon)
    grid = _grid_around(site_xy, epsg, half_m=12000.0, res=100.0, slope_per_m=0.0)

    offsets = np.linspace(-500.0, 8500.0, 19)
    coords = _coords(inverse, site_xy, offsets, np.zeros_like(offsets))
    feature = Feature(
        9001,
        "way",
        "ScenarioTidalRiver",
        "river",
        {"waterway": "river", "tidal": "yes"},
        coords,
        False,
    )
    water.measure_feature(
        feature,
        site_xy=site_xy,
        lat=lat,
        lon=lon,
        epsg=epsg,
        grid=grid,
        meso_radius_m=8000.0,
    )


def test_scenario_hidden_kind_and_no_flow():
    lat, lon = 51.5, -0.1
    epsg, site_xy, inverse = _transformers(lat, lon)
    offsets = np.array([0.0, 150.0, 300.0])
    coords = _coords(inverse, site_xy, offsets, np.zeros_like(offsets))
    feature = Feature(
        9002,
        "way",
        "ScenarioCulvert",
        "river",
        {"waterway": "river", "tunnel": "culvert"},
        coords,
        False,
    )
    water.measure_feature(
        feature,
        site_xy=site_xy,
        lat=lat,
        lon=lon,
        epsg=epsg,
        grid=None,
    )


def test_scenario_loop_decision():
    lat, lon = 51.5, -0.1
    epsg, site_xy, inverse = _transformers(lat, lon)
    angles = np.linspace(0.0, 2.0 * np.pi, 80)
    dx = 1000.0 * np.cos(angles)
    dy = 1000.0 * np.sin(angles)
    coords = _coords(inverse, site_xy, dx, dy)
    feature = Feature(
        9003,
        "way",
        "ScenarioLoop",
        "river",
        {"waterway": "river"},
        coords,
        True,
    )
    water.measure_feature(
        feature,
        site_xy=site_xy,
        lat=lat,
        lon=lon,
        epsg=epsg,
        grid=None,
    )


def test_scenario_flow_agreement_after_measure_water():
    lat, lon = 51.5, -0.1
    epsg, site_xy, inverse = _transformers(lat, lon)
    grid = _grid_around(site_xy, epsg, half_m=22000.0, res=100.0, slope_per_m=0.01)

    main_x = site_xy[0] + np.linspace(-2400.0, 2400.0, 25)
    main_y = np.full(25, site_xy[1])
    agree_x = site_xy[0] + np.linspace(2400.0, -2400.0, 25)
    agree_y = np.full(25, site_xy[1] + 800.0)

    elements = [
        _way(9101, "ScenarioMain", inverse, main_x, main_y),
        _way(9102, "ScenarioAgree", inverse, agree_x, agree_y),
    ]
    for index, y_offset in enumerate((1000.0, 2000.0, 3000.0), start=1):
        xs = site_xy[0] + np.array([15000.0, 14000.0])
        ys = np.full(2, site_xy[1] + y_offset)
        elements.append(_way(9110 + index, f"ScenarioDummy{index}", inverse, xs, ys))

    payload = {"elements": elements}
    water.measure_water(
        lat,
        lon,
        epsg=epsg,
        grid=grid,
        site_xy=site_xy,
        radius_m=8000,
        allow_network=False,
        max_features=2000,
        payload=payload,
        wide_payload=None,
    )


def test_scenario_validate_i04_and_i05_edges():
    pack = {
        "schema": "site_pack/1",
        "site": {"elev_m": 30.0},
        "sectors": [],
        "four_spirits": {},
        "water": [
            {
                "id": "scenario-i04",
                "kind": "river",
                "nearest_m": 500.0,
                "in_mountain": "坤",
                "out_mountain": "辰",
                "loop": None,
                "confluences": [],
                "water_mouth": {
                    "mountain": "乙",
                    "closure_index": 0.2,
                    "closure_confidence": "low",
                    "enclosure": 0.2,
                    "width_capped": False,
                    "capped_sides": 2,
                    "width_m": 4850.0,
                    "left_hill_m": 10.0,
                    "right_hill_m": 20.0,
                },
            },
            {
                "id": "scenario-i05",
                "kind": "river",
                "nearest_m": 600.0,
                "in_mountain": "坤",
                "out_mountain": "辰",
                "loop": {
                    "gap_m": 1000.0,
                    "along_m": 5000.0,
                    "ratio": 5.0,
                    "site_inside": False,
                },
                "confluences": [],
            },
        ],
        "quality": {"warnings": [], "notes": []},
        "algo": {"water": "scenario", "terrain": "scenario"},
        "attribution": [],
    }
    validate.validate(pack)
<<<FILE bugs.json
{
  "REQ-0002#C1": "merge_by_name при разрыве больше max_gap сначала записывает одну линию с ways=d, а затем следующую с ways=общему числу входных кусков: для двух далёких кусков получается список ways [1, 2] вместо [1, 1], сумма 3 вместо 2.",
  "REQ-0005#C1": "measure_feature вызывает _line_of_sight(grid, np.zeros(2), [абсолютные координаты выхода]), тогда как DEM и выход заданы в абсолютных координатах UTM. Начало видимости берётся из точки (0, 0), вне сетки, поэтому outflow_visible получается None даже когда участок и водные врата лежат в сетке.",
  "REQ-0006#C3": "measure_water после measure_feature перезаписывает flow_agree каждого объекта значением flow_share >= 0.6, где flow_share — общая доля совпадений по всем кускам OSM. В результате flow_agree перестаёт показывать согласие flow_dem_dir и flow_osm_dir для данного водотока и может быть неверным для реки с расхождением.",
  "REQ-0010#C1": "validate проверяет I-04 только при capped_sides >= 2 И width_capped is True. Пакет с capped_sides=2 и заданным closure_index, но с width_capped=false или без этого флага, не получает I-04, хотя по документации двух упёршихся сторон достаточно для запрета closure_index.",
  "REQ-0010#C2": "validate для I-05 проверяет только наличие ratio и ratio >= 3, но не требует site_inside=true. Пакет с loop.ratio >= 3 и site_inside=false принимается без I-05, хотя по условию петли участок обязан лежать внутри контура."
}
>>>

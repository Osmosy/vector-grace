<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 30050, "completion_tokens": 31379, "total_tokens": 61429, "prompt_tokens_details": {"cached_tokens": 29696}, "completion_tokens_details": {"reasoning_tokens": 22878}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.01896959, "allowance": 0.01138175, "tokens": {"input": 354, "output": 31379, "reasoning": 22878, "cache_read": 29696, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Скрытая вода: culvert, covered или underground должны распознаваться как скрытая вода, обычный водоток — нет.",
    "source": "README.md, раздел «Вода»; src/geosite/water.py: is_hidden",
    "claims": [
      {
        "id": "C1",
        "text": "Для тегов tunnel=culvert, covered=yes и location=underground проверка возвращает true и совпадает с независимым ожиданием.",
        "expect": [
          {
            "match": {
              "event": {"eq": "WATER.HIDDEN"},
              "detail.expected": {"eq": true},
              "detail.actual": {"eq": true},
              "detail.ok": {"eq": true}
            },
            "min": 1
          },
          {
            "none": {
              "event": {"eq": "WATER.HIDDEN"},
              "detail.ok": {"eq": false}
            }
          }
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "Куски одной реки с одним именем и типом склеиваются, если разрыв не больше 150 м; далёкие куски и разные имена остаются отдельными линиями.",
    "source": "README.md, раздел «Вода»; src/geosite/water.py: merge_by_name",
    "claims": [
      {
        "id": "C1",
        "text": "Два соприкасающихся куска одной реки дают одну линию.",
        "expect": [
          {
            "match": {
              "event": {"eq": "WATER.MERGE"},
              "detail.case": {"eq": "contiguous"},
              "detail.output_n": {"eq": 1},
              "detail.ok": {"eq": true}
            },
            "min": 1
          },
          {
            "none": {
              "event": {"eq": "WATER.MERGE"},
              "detail.ok": {"eq": false}
            }
          }
        ]
      },
      {
        "id": "C2",
        "text": "Два далёких куска одной реки не склеиваются.",
        "expect": [
          {
            "match": {
              "event": {"eq": "WATER.MERGE"},
              "detail.case": {"eq": "distant"},
              "detail.output_n": {"eq": 2},
              "detail.ok": {"eq": true}
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C3",
        "text": "Куски рек с разными именами не склеиваются.",
        "expect": [
          {
            "match": {
              "event": {"eq": "WATER.MERGE"},
              "detail.case": {"eq": "different_names"},
              "detail.output_n": {"eq": 2},
              "detail.ok": {"eq": true}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "Излучина ищется по паре близких точек русла с разбегом по длине не меньше 1.5 км; отношение вдоль/разрыв должно быть согласовано с геометрией, а прямая линия излучиной не считается.",
    "source": "src/geosite/water.py: _detect_loop; README.md, раздел «Вода»",
    "claims": [
      {
        "id": "C1",
        "text": "Найденная кандидатная излучина имеет согласованное отношение along/gap и не меньше 1.5.",
        "expect": [
          {
            "none": {
              "event": {"eq": "LOOP.DETECT"},
              "detail.ratio_ok": {"eq": false}
            }
          }
        ]
      },
      {
        "id": "C2",
        "text": "На замкнутой петле находится отношение не меньше 5.",
        "expect": [
          {
            "match": {
              "event": {"eq": "LOOP.DETECT"},
              "detail.present": {"eq": true},
              "detail.ratio_ok": {"eq": true},
              "detail.ratio": {"gte": 5}
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C3",
        "text": "На прямой линии излучина не находится.",
        "expect": [
          {
            "match": {
              "event": {"eq": "LOOP.DETECT"},
              "detail.present": {"eq": false}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "В измерении воды скрытый водоток получает kind=culvert; петлёй считается только участок с ratio≥3 и site_inside; выбор направления течения не может быть без правила.",
    "source": "README.md, раздел «Вода»; src/geosite/water.py: measure_feature",
    "claims": [
      {
        "id": "C1",
        "text": "Скрытый водоток превращается в culvert, а его правило течения равно 0.",
        "expect": [
          {
            "match": {
              "event": {"eq": "WATER.FEATURE"},
              "detail.hidden": {"eq": true},
              "detail.kind_correct": {"eq": true},
              "detail.result_kind": {"eq": "culvert"},
              "detail.flow_rule": {"eq": 0}
            },
            "min": 1
          },
          {
            "none": {
              "event": {"eq": "WATER.FEATURE"},
              "detail.kind_correct": {"eq": false}
            }
          }
        ]
      },
      {
        "id": "C2",
        "text": "На синтетической U-образной излучине внутри неё ставится loop и bend_kind=loop; любой найденный loop удовлетворяет ratio≥3 и site_inside.",
        "expect": [
          {
            "match": {
              "event": {"eq": "WATER.FEATURE"},
              "detail.loop_present": {"eq": true},
              "detail.loop_valid": {"eq": true},
              "detail.bend_kind": {"eq": "loop"}
            },
            "min": 1
          },
          {
            "none": {
              "event": {"eq": "WATER.FEATURE"},
              "detail.loop_valid": {"eq": false}
            }
          }
        ]
      },
      {
        "id": "C3",
        "text": "Выбранное направление всегда сопровождается допустимым правилом.",
        "expect": [
          {
            "none": {
              "event": {"eq": "WATER.FEATURE"},
              "detail.flow_rule_ok": {"eq": false}
            }
          }
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "Водные врата: ширина до подъёма на 20 м, не дальше 3 км в сторону; при двух упёршихся сторонах closure_index=null и flat_valley; closure_index связан с enclosure; уверенность задаётся правилами.",
    "source": "docs/calc/water_mouth.md; README.md, раздел «Вода»; src/geosite/water.py: _water_mouth",
    "claims": [
      {
        "id": "C1",
        "text": "На плоскости обе стороны упираются, closure_index отсутствует, причина flat_valley, уверенность low.",
        "expect": [
          {
            "match": {
              "event": {"eq": "WATER.MOUTH"},
              "detail.capped_sides": {"eq": 2},
              "detail.closure_is_null": {"eq": true},
              "detail.closure_reason": {"eq": "flat_valley"},
              "detail.closure_confidence": {"eq": "low"}
            },
            "min": 1
          },
          {
            "none": {
              "event": {"eq": "WATER.MOUTH"},
              "detail.flat_bad": {"eq": true}
            }
          }
        ]
      },
      {
        "id": "C2",
        "text": "Флаг width_capped совпадает с наличием хотя бы одной упёршейся стороны.",
        "expect": [
          {
            "none": {
              "event": {"eq": "WATER.MOUTH"},
              "detail.cap_flag_bad": {"eq": true}
            }
          }
        ]
      },
      {
        "id": "C3",
        "text": "closure_index согласован с формулой enclosure/(1+enclosure).",
        "expect": [
          {
            "none": {
              "event": {"eq": "WATER.MOUTH"},
              "detail.relation_bad": {"eq": true}
            }
          }
        ]
      },
      {
        "id": "C4",
        "text": "closure_confidence не нарушает правила low/high для упёртых сторон и краёв enclosure.",
        "expect": [
          {
            "none": {
              "event": {"eq": "WATER.MOUTH"},
              "detail.conf_bad": {"eq": true}
            }
          }
        ]
      },
      {
        "id": "C5",
        "text": "V-образная долина с крутыми склонами даёт высокий closure_index и уверенность high.",
        "expect": [
          {
            "match": {
              "event": {"eq": "WATER.MOUTH"},
              "detail.closure_index": {"gte": 0.9},
              "detail.closure_confidence": {"eq": "high"}
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C6",
        "text": "Хотя бы в одном случае флаг width_capped=true сопровождается ненулевым числом упёршихся сторон.",
        "expect": [
          {
            "match": {
              "event": {"eq": "WATER.MOUTH"},
              "detail.width_capped": {"eq": true},
              "detail.capped_sides": {"gt": 0}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "Слияния водотоков: возвращаются пересечения и общие концы, близкие точки одной пары схлопываются до 50 м, расстояния не больше радиуса, список отсортирован и ограничен max_per_line.",
    "source": "src/geosite/water.py: find_confluences; README.md, раздел «Вода»",
    "claims": [
      {
        "id": "C1",
        "text": "Ни одно слияние не нарушает радиус, сортировку, лимит на линию или правило схлопывания близких дублей.",
        "expect": [
          {
            "none": {
              "event": {"eq": "CONFLUENCE.CHECK"},
              "detail.bad": {"eq": true}
            }
          }
        ]
      },
      {
        "id": "C2",
        "text": "На синтетических пересечениях находятся слияния.",
        "expect": [
          {
            "match": {
              "event": {"eq": "CONFLUENCE.CHECK"},
              "detail.total": {"gt": 0},
              "detail.bad": {"eq": false}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0007": {
    "text": "Проверка положения участка между ветвями русла согласованно сообщает between_branches и пару секторов.",
    "source": "src/geosite/water.py: site_between_branches",
    "claims": [
      {
        "id": "C1",
        "text": "Признак between_branches согласован с наличием или отсутствием пары секторов.",
        "expect": [
          {
            "none": {
              "event": {"eq": "BRANCHES.CHECK"},
              "detail.pair_ok": {"eq": false}
            }
          }
        ]
      },
      {
        "id": "C2",
        "text": "Между двумя ветвями возвращается true и пара секторов.",
        "expect": [
          {
            "match": {
              "event": {"eq": "BRANCHES.CHECK"},
              "detail.between_branches": {"eq": true},
              "detail.pair_present": {"eq": true}
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C3",
        "text": "При одной ветви возвращается false и пары нет.",
        "expect": [
          {
            "match": {
              "event": {"eq": "BRANCHES.CHECK"},
              "detail.between_branches": {"eq": false},
              "detail.pair_present": {"eq": false}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0008": {
    "text": "validate возвращает нарушения с кодами из I-01…I-12 и исправно ловит эвристические поля без парной уверенности и выбор течения без правила.",
    "source": "src/geosite/validate.py; README.md, раздел «Защита от неверных расчётов»; tests/test_validate.py",
    "claims": [
      {
        "id": "C1",
        "text": "В списке нарушений только допустимые коды и у каждого есть code, path и message.",
        "expect": [
          {
            "none": {
              "event": {"eq": "VALIDATE.DONE"},
              "detail.unknown_code": {"eq": true}
            }
          },
          {
            "none": {
              "event": {"eq": "VALIDATE.DONE"},
              "detail.bad_shape": {"eq": true}
            }
          }
        ]
      },
      {
        "id": "C2",
        "text": "Корректный базовый пакет проходит без нарушений.",
        "expect": [
          {
            "match": {
              "event": {"eq": "VALIDATE.DONE"},
              "detail.n_codes": {"eq": 0}
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C3",
        "text": "Для каждого из двенадцати кодов есть хотя бы один испорченный пакет, где он обнаружен.",
        "expect": [
          {"match": {"event": {"eq": "VALIDATE.DONE"}, "detail.has_i01": {"eq": true}}, "min": 1},
          {"match": {"event": {"eq": "VALIDATE.DONE"}, "detail.has_i02": {"eq": true}}, "min": 1},
          {"match": {"event": {"eq": "VALIDATE.DONE"}, "detail.has_i03": {"eq": true}}, "min": 1},
          {"match": {"event": {"eq": "VALIDATE.DONE"}, "detail.has_i04": {"eq": true}}, "min": 1},
          {"match": {"event": {"eq": "VALIDATE.DONE"}, "detail.has_i05": {"eq": true}}, "min": 1},
          {"match": {"event": {"eq": "VALIDATE.DONE"}, "detail.has_i06": {"eq": true}}, "min": 1},
          {"match": {"event": {"eq": "VALIDATE.DONE"}, "detail.has_i07": {"eq": true}}, "min": 1},
          {"match": {"event": {"eq": "VALIDATE.DONE"}, "detail.has_i08": {"eq": true}}, "min": 1},
          {"match": {"event": {"eq": "VALIDATE.DONE"}, "detail.has_i09": {"eq": true}}, "min": 1},
          {"match": {"event": {"eq": "VALIDATE.DONE"}, "detail.has_i10": {"eq": true}}, "min": 1},
          {"match": {"event": {"eq": "VALIDATE.DONE"}, "detail.has_i11": {"eq": true}}, "min": 1},
          {"match": {"event": {"eq": "VALIDATE.DONE"}, "detail.has_i12": {"eq": true}}, "min": 1}
        ]
      },
      {
        "id": "C4",
        "text": "Нарушения I-10 для пары closure_index/enclosure и I-08 для течения без правила не пропускаются.",
        "expect": [
          {
            "none": {
              "event": {"eq": "VALIDATE.DONE"},
              "detail.closure_pair_uncaught": {"eq": true}
            }
          },
          {
            "none": {
              "event": {"eq": "VALIDATE.DONE"},
              "detail.flow_rule_uncaught": {"eq": true}
            }
          }
        ]
      }
    ]
  },
  "REQ-0009": {
    "text": "apply_to_pack записывает в quality результат проверки: valid=true только без нарушений, а список нарушений сохраняется.",
    "source": "src/geosite/validate.py: apply_to_pack; tests/test_validate.py",
    "claims": [
      {
        "id": "C1",
        "text": "Флаг valid и сохранённый список нарушений соответствуют переданному списку.",
        "expect": [
          {
            "none": {
              "event": {"eq": "VALIDATION.APPLY"},
              "detail.bad": {"eq": true}
            }
          }
        ]
      },
      {
        "id": "C2",
        "text": "Пакет с нарушениями помечается valid=false.",
        "expect": [
          {
            "match": {
              "event": {"eq": "VALIDATION.APPLY"},
              "detail.expected_valid": {"eq": false},
              "detail.valid": {"eq": false},
              "detail.bad": {"eq": false}
            },
            "min": 1
          }
        ]
      }
    ]
  }
}
>>>
<<<FILE provers.py
from __future__ import annotations

import math

from probe import emit


def _arg(args, name, default=None, pos=None):
    if isinstance(args, dict):
        if name in args:
            return args[name]
        kwargs = args.get("kwargs")
        if isinstance(kwargs, dict) and name in kwargs:
            return kwargs[name]
        positional = args.get("args")
        if pos is not None and isinstance(positional, (list, tuple)) and len(positional) > pos:
            return positional[pos]
    elif isinstance(args, (list, tuple)) and pos is not None and len(args) > pos:
        return args[pos]
    return default


def _f(value):
    if value is None or isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if math.isnan(number):
        return None
    return number


def _bool(value):
    return bool(value) if value is not None else False


def _haversine_m(a, b):
    lon1, lat1 = float(a[0]), float(a[1])
    lon2, lat2 = float(b[0]), float(b[1])
    r = 6371008.8
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    x = math.sin(dphi / 2.0) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dl / 2.0) ** 2
    return 2.0 * r * math.asin(min(1.0, math.sqrt(x)))


def _expected_hidden(tags):
    tags = tags or {}
    if str(tags.get("tunnel") or "").lower() == "culvert":
        return True
    if str(tags.get("covered") or "").lower() in {"yes", "culvert"}:
        return True
    return str(tags.get("location") or "").lower() == "underground"


def prove_is_hidden(args, result):
    tags = _arg(args, "tags", {}, 0) or {}
    expected = _expected_hidden(tags)
    actual = _bool(result)
    emit("WATER.HIDDEN", req=["REQ-0001"], detail={
        "expected": expected,
        "actual": actual,
        "ok": expected == actual,
    })


def prove_merge_by_name(args, result):
    features = list(_arg(args, "features", [], 0) or [])
    out = list(result or [])
    ok = True
    input_named = {getattr(f, "name", None) for f in features if getattr(f, "name", None)}
    out_named = {getattr(m, "name", None) for m in out if getattr(m, "name", None)}
    if not out_named <= input_named:
        ok = False

    case = "other"
    expected = None
    if len(features) == 2:
        a, b = features
        a_name, b_name = getattr(a, "name", None), getattr(b, "name", None)
        a_kind, b_kind = getattr(a, "kind", None), getattr(b, "kind", None)
        a_coords = list(getattr(a, "coords", []) or [])
        b_coords = list(getattr(b, "coords", []) or [])
        if a_name and b_name and a_coords and b_coords:
            if a_name != b_name:
                case, expected = "different_names", 2
            elif a_kind != b_kind:
                case, expected = "different_kind", 2
            else:
                a_ends = [a_coords[0], a_coords[-1]]
                b_ends = [b_coords[0], b_coords[-1]]
                best = min(_haversine_m(x, y) for x in a_ends for y in b_ends)
                if best <= 150.0:
                    case, expected = "contiguous", 1
                else:
                    case, expected = "distant", 2

    if expected is not None and len(out) != expected:
        ok = False

    emit("WATER.MERGE", req=["REQ-0002"], detail={
        "input_n": len(features),
        "output_n": len(out),
        "case": case,
        "ok": ok,
    })


def prove_detect_loop(args, result):
    present = result is not None
    ratio = _f((result or {}).get("ratio")) if present else None
    gap = _f((result or {}).get("gap_m")) if present else None
    along = _f((result or {}).get("along_m")) if present else None
    ratio_ok = True
    if present:
        if ratio is None or ratio < 1.5 - 1e-9:
            ratio_ok = False
        if gap is not None and along is not None and gap > 0:
            recomputed = along / gap
            tolerance = max(0.05, 0.01 * abs(recomputed))
            if ratio is None or abs(ratio - recomputed) > tolerance:
                ratio_ok = False
        else:
            ratio_ok = False

    emit("LOOP.DETECT", req=["REQ-0003"], detail={
        "present": present,
        "ratio": ratio,
        "gap_m": gap,
        "along_m": along,
        "ratio_ok": ratio_ok,
    })


def prove_site_between_branches(args, result):
    result = result or {}
    between = _bool(result.get("between_branches"))
    pair = result.get("pair_deg")
    pair_present = isinstance(pair, (list, tuple)) and len(pair) == 2
    pair_ok = (between and pair_present) or ((not between) and pair is None)
    emit("BRANCHES.CHECK", req=["REQ-0007"], detail={
        "between_branches": between,
        "pair_present": pair_present,
        "pair_ok": pair_ok,
    })


def prove_find_confluences(args, result):
    result = result or {}
    radius = _arg(args, "radius_m", 8000.0, 3)
    max_per = _arg(args, "max_per_line", 5, 5)
    radius = _f(radius)
    if radius is None:
        radius = 8000.0
    try:
        max_per = int(max_per)
    except (TypeError, ValueError):
        max_per = 5

    bad = False
    total = 0
    max_len = 0
    for items in result.values():
        items = list(items or [])
        total += len(items)
        max_len = max(max_len, len(items))
        if len(items) > max_per:
            bad = True
        distances = []
        for item in items:
            dist = _f((item or {}).get("dist_m"))
            distances.append(dist)
            if dist is None or dist < 0.0 or dist > radius + 0.2:
                bad = True
        if any(a is None for a in distances):
            bad = True
        else:
            if any(distances[i] > distances[i + 1] + 1e-9 for i in range(len(distances) - 1)):
                bad = True
        for i in range(len(items)):
            with_i = str((items[i] or {}).get("with"))
            dist_i = _f((items[i] or {}).get("dist_m"))
            for j in range(i + 1, len(items)):
                with_j = str((items[j] or {}).get("with"))
                dist_j = _f((items[j] or {}).get("dist_m"))
                if with_i == with_j and dist_i is not None and dist_j is not None:
                    if abs(dist_i - dist_j) < 49.9:
                        bad = True

    emit("CONFLUENCE.CHECK", req=["REQ-0006"], detail={
        "total": total,
        "max_len": max_len,
        "bad": bad,
    })


def prove_water_mouth(args, result):
    if not isinstance(result, dict):
        return
    capped_sides = int(result.get("capped_sides") or 0)
    width_capped = _bool(result.get("width_capped"))
    closure = _f(result.get("closure_index"))
    enclosure = _f(result.get("enclosure"))
    reason = result.get("closure_reason")
    confidence = result.get("closure_confidence")

    flat_bad = capped_sides >= 2 and not (closure is None and reason == "flat_valley")
    cap_flag_bad = width_capped != (capped_sides > 0)

    relation_bad = False
    if closure is not None:
        if enclosure is None:
            relation_bad = True
        else:
            expected_closure = enclosure / (1.0 + enclosure)
            if abs(closure - expected_closure) > 0.005:
                relation_bad = True

    conf_bad = confidence not in {"low", "medium", "high"}
    if capped_sides > 0 and confidence != "low":
        conf_bad = True
    if enclosure is not None:
        if enclosure < 0.045 and confidence != "low":
            conf_bad = True
        if enclosure >= 0.21 and confidence != "high":
            conf_bad = True

    emit("WATER.MOUTH", req=["REQ-0005"], detail={
        "capped_sides": capped_sides,
        "width_capped": width_capped,
        "closure_index": closure,
        "closure_is_null": closure is None,
        "closure_reason": reason,
        "enclosure": enclosure,
        "closure_confidence": confidence,
        "flat_bad": flat_bad,
        "cap_flag_bad": cap_flag_bad,
        "relation_bad": relation_bad,
        "conf_bad": conf_bad,
    })


def prove_measure_feature(args, result):
    if result is None:
        return
    feature = _arg(args, "feature", None, 0)
    if feature is None:
        return
    tags = getattr(feature, "tags", {}) or {}
    hidden = bool(getattr(feature, "hidden", False)) or _expected_hidden(tags)
    input_kind = getattr(feature, "kind", None)
    expected_kind = "culvert" if hidden else input_kind
    result_kind = getattr(result, "kind", None)
    kind_correct = result_kind == expected_kind

    loop = getattr(result, "loop", None)
    loop_present = loop is not None
    loop_ratio = _f((loop or {}).get("ratio")) if loop_present else None
    loop_inside = (loop or {}).get("site_inside") if loop_present else None
    loop_valid = True
    if loop_present:
        if loop_ratio is None or loop_ratio < 3.0 - 1e-9:
            loop_valid = False
        if loop_inside is not True:
            loop_valid = False
    bend_kind = getattr(result, "bend_kind", None)
    if bend_kind == "loop" and not loop_present:
        loop_valid = False

    flow_chosen = getattr(result, "flow_chosen", None)
    flow_rule = getattr(result, "flow_rule", None)
    flow_confidence = getattr(result, "flow_confidence", None)
    flow_rule_ok = True
    if flow_chosen is not None and flow_rule is None:
        flow_rule_ok = False
    if flow_rule == 0 and flow_chosen is not None:
        flow_rule_ok = False
    if flow_rule is not None and flow_rule not in {0, 1, 2, 3, 4, 5}:
        flow_rule_ok = False
    if flow_confidence not in {"low", "medium", "high"}:
        flow_rule_ok = False

    emit("WATER.FEATURE", req=["REQ-0004"], detail={
        "hidden": hidden,
        "input_kind": input_kind,
        "result_kind": result_kind,
        "kind_correct": kind_correct,
        "loop_present": loop_present,
        "loop_ratio": loop_ratio,
        "loop_inside": loop_inside,
        "loop_valid": loop_valid,
        "bend_kind": bend_kind,
        "flow_chosen": flow_chosen,
        "flow_rule": flow_rule,
        "flow_confidence": flow_confidence,
        "flow_rule_ok": flow_rule_ok,
    })


_ALLOWED_CODES = {f"I-{i:02d}" for i in range(1, 13)}


def prove_validate(args, result):
    pack = _arg(args, "pack", None, 0)
    violations = list(result or [])
    codes = []
    unknown_code = False
    bad_shape = False
    for item in violations:
        if not isinstance(item, dict):
            bad_shape = True
            continue
        for key in ("code", "path", "message"):
            if key not in item:
                bad_shape = True
        code = str(item.get("code"))
        codes.append(code)
        if code not in _ALLOWED_CODES:
            unknown_code = True

    has = {f"has_i{i:02d}": False for i in range(1, 13)}
    for code in codes:
        for i in range(1, 13):
            if code == f"I-{i:02d}":
                has[f"has_i{i:02d}"] = True

    closure_pair_uncaught = False
    flow_rule_uncaught = False
    if isinstance(pack, dict):
        for water_item in pack.get("water") or []:
            if not isinstance(water_item, dict):
                continue
            mouth = water_item.get("water_mouth") or {}
            if isinstance(mouth, dict):
                needs_conf = ("closure_index" in mouth) or ("enclosure" in mouth)
                has_conf = "closure_confidence" in mouth
                if needs_conf and not has_conf and "I-10" not in codes:
                    closure_pair_uncaught = True
            if water_item.get("flow_chosen") and water_item.get("flow_rule") is None and "I-08" not in codes:
                flow_rule_uncaught = True

    detail = {
        "n_codes": len(violations),
        "unknown_code": unknown_code,
        "bad_shape": bad_shape,
        "closure_pair_uncaught": closure_pair_uncaught,
        "flow_rule_uncaught": flow_rule_uncaught,
    }
    detail.update(has)
    emit("VALIDATE.DONE", req=["REQ-0008"], detail=detail)


def prove_apply_to_pack(args, result):
    violations = _arg(args, "violations", [], 1)
    violations = list(violations or [])
    expected_valid = len(violations) == 0
    result = result or {}
    quality = result.get("quality") or {}
    actual_valid = quality.get("valid")
    stored = quality.get("violations")
    bad = (actual_valid != expected_valid) or (stored != violations)
    emit("VALIDATION.APPLY", req=["REQ-0009"], detail={
        "expected_valid": expected_valid,
        "valid": actual_valid,
        "n_violations": len(violations),
        "bad": bad,
    })


PROVE = {
    "geosite.water:is_hidden": prove_is_hidden,
    "geosite.water:merge_by_name": prove_merge_by_name,
    "geosite.water:_detect_loop": prove_detect_loop,
    "geosite.water:site_between_branches": prove_site_between_branches,
    "geosite.water:find_confluences": prove_find_confluences,
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.validate:validate": prove_validate,
    "geosite.validate:apply_to_pack": prove_apply_to_pack,
}
>>>
<<<FILE test_scenario.py
from __future__ import annotations

import numpy as np
from pyproj import Transformer

from geosite import water
from geosite.water import Feature


def test_scenario_water_loop_hidden_and_flow():
    epsg = 32630
    site_xy = np.array([500000.0, 5700000.0])
    inv = Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
    site_lon, site_lat = inv.transform(float(site_xy[0]), float(site_xy[1]))

    left = [(0.0, float(y)) for y in range(0, 3001, 100)]
    top = [(float(x), 3000.0) for x in range(100, 1001, 100)]
    right = [(1000.0, float(y)) for y in range(2900, -1, -100)]
    rel_u = left + top + right
    abs_u = [(site_xy[0] + x, site_xy[1] + y) for x, y in rel_u]
    lons, lats = inv.transform([p[0] for p in abs_u], [p[1] for p in abs_u])
    coords_u = [(float(lon), float(lat)) for lon, lat in zip(lons, lats)]
    loop_feature = Feature(1, "way", "Loop", "river", {}, coords_u, False)
    loop_feature.key = "osm-Loop-river-1"
    water.measure_feature(
        loop_feature,
        site_xy=site_xy,
        lat=site_lat,
        lon=site_lon,
        epsg=epsg,
        grid=None,
    )

    rel_hidden = [(-500.0, 0.0), (500.0, 0.0)]
    abs_hidden = [(site_xy[0] + x, site_xy[1] + y) for x, y in rel_hidden]
    lons_h, lats_h = inv.transform([p[0] for p in abs_hidden], [p[1] for p in abs_hidden])
    coords_hidden = [(float(lon), float(lat)) for lon, lat in zip(lons_h, lats_h)]
    hidden_feature = Feature(
        2, "way", "Culvert", "river",
        {"tunnel": "culvert", "waterway": "stream"},
        coords_hidden, False,
    )
    hidden_feature.key = "osm-Culvert-river-2"
    water.measure_feature(
        hidden_feature,
        site_xy=site_xy,
        lat=site_lat,
        lon=site_lon,
        epsg=epsg,
        grid=None,
    )
>>>
<<<FILE bugs.json
{}
>>>

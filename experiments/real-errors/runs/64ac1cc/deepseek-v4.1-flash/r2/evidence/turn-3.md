<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 75888, "completion_tokens": 17444, "total_tokens": 93332, "prompt_tokens_details": {"cached_tokens": 64256}, "completion_tokens_details": {"reasoning_tokens": 6148}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.01240397, "allowance": 0.00744238, "tokens": {"input": 11632, "output": 17444, "reasoning": 6148, "cache_read": 64256, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Водные врата: профиль поперёк течения идёт до 3 км в каждую сторону, упор в предел честно записывается, при двух упорах closure_index равен null с причиной flat_valley, enclosure и closure_index считаются по опубликованной формуле, а closure_confidence следует порогам.",
    "source": "docs/calc/water_mouth.md; src/geosite/water.py::_water_mouth",
    "claims": [
      {
        "id": "C1",
        "text": "width_capped и capped_sides согласованы; при двух упорах closure_index отсутствует, а причина равна flat_valley.",
        "expect": [
          {"match": {"event": "WATER.MOUTH"}, "min": 1},
          {"none": {"detail.bad_cap_state": {"eq": true}}},
          {"none": {"detail.bad_flat_state": {"eq": true}}}
        ]
      },
      {
        "id": "C2",
        "text": "enclosure равен среднему высот бортов, делённому на полуширину; closure_index монотонен в [0,1]; closure_confidence соответствует документированным порогам.",
        "expect": [
          {"none": {"detail.bad_formula": {"eq": true}}},
          {"none": {"detail.bad_confidence": {"eq": true}}},
          {"none": {"detail.bad_index_range": {"eq": true}}}
        ]
      },
      {
        "id": "C3",
        "text": "V-образная долина со склонами 30° даёт высокую замкнутость без упора, а плоская равнина — null/flat_valley с двумя упорами.",
        "expect": [
          {"match": {"event": "WATER.MOUTH", "detail.v_valley_ok": {"eq": true}}, "min": 1},
          {"match": {"event": "WATER.MOUTH", "detail.flat_valley_ok": {"eq": true}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "Видимость ухода воды — прямая видимость по рельефу из точки участка с глазом 2 м, а не из произвольной точки системы координат.",
    "source": "README.md, таблица «Вода»: видимость ухода воды; src/geosite/water.py::measure_feature/_line_of_sight",
    "claims": [
      {
        "id": "C1",
        "text": "Если вода покидает круг 8 км и есть DEM, outflow_visible согласуется с независимой проверкой видимости из site_xy.",
        "expect": [
          {"match": {"event": "WATER.MEASURE_FEATURE"}, "min": 1},
          {"none": {"detail.visibility_mismatch": {"eq": true}}}
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "Если в круге 2 км нет ни метра русла, вход и выход воды не измерены: in_mountain, out_mountain, flow_chosen и flow_confidence не должны выдаваться как результат.",
    "source": "docs/calc/invariants.md, I-07b, строка «вне круга выборки» (7.4.0)",
    "claims": [
      {
        "id": "C1",
        "text": "При length_2km_m = 0 в результате нет гор входа/выхода и выбранного направления течения.",
        "expect": [
          {"match": {"event": "WATER.MEASURE_FEATURE"}, "min": 1},
          {"none": {"detail.no_circle_has_flow_fields": {"eq": true}}}
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "length_2km_m — это длина русла, действительно лежащая внутри круга 2 км, а не сумма целых отрезков по признаку середины.",
    "source": "docs/calc/invariants.md, I-07a/I-07b; src/geosite/water.py::_coverage_m",
    "claims": [
      {
        "id": "C1",
        "text": "Возвращённая длина в круге совпадает с геометрически обрезанной длиной ломаной в пределах 1 м.",
        "expect": [
          {"match": {"event": "WATER.COVERAGE"}, "min": 1},
          {"none": {"detail.coverage_mismatch": {"eq": true}}}
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "Пересечения русла с окружностью 2 км или другого радиуса находятся геометрически, в том числе когда оба конца отрезка лежат вне круга, а сам отрезок его пересекает.",
    "source": "README.md: азимуты входа и выхода из круга 2 км; src/geosite/water.py::_crossings_with_circle",
    "claims": [
      {
        "id": "C1",
        "text": "Если у ломаной есть пересечение с окружностью, список пересечений не пуст.",
        "expect": [
          {"match": {"event": "WATER.CROSSINGS"}, "min": 1},
          {"none": {"detail.crossing_missed": {"eq": true}}}
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "clip_near возвращает все куски ломаной, попадающие в круг, сохраняя границу круга; вышедшие за предел точки в результат не попадают.",
    "source": "src/geosite/water.py::clip_near, docstring",
    "claims": [
      {
        "id": "C1",
        "text": "В результате нет точек вне круга, а проходящий через круг отрезок не теряется целиком.",
        "expect": [
          {"match": {"event": "WATER.CLIP"}, "min": 1},
          {"none": {"detail.clip_outside": {"eq": true}}},
          {"none": {"detail.clip_missed": {"eq": true}}}
        ]
      }
    ]
  },
  "REQ-0007": {
    "text": "Для видимого водотока совпадение гор входа и выхода получает причину из I-07b; короткий кусок или касательная у river/stream с выбранным течением понижают flow_confidence до low; скрытая вода из этой проверки исключена.",
    "source": "docs/calc/invariants.md, I-07a/I-07b",
    "claims": [
      {
        "id": "C1",
        "text": "Видимое русло с одинаковыми непустыми горами входа и выхода и ненулевой длиной имеет same_mountain_reason.",
        "expect": [
          {"none": {"detail.bad_same_mountain_no_reason": {"eq": true}}}
        ]
      },
      {
        "id": "C2",
        "text": "Для причины «короткий кусок» или «касательная» при наличии flow_chosen уверенность равна low.",
        "expect": [
          {"none": {"detail.bad_short_tangent_confidence": {"eq": true}}}
        ]
      },
      {
        "id": "C3",
        "text": "У скрытого водотока причина совпадения гор не выставляется.",
        "expect": [
          {"none": {"detail.bad_reason_hidden": {"eq": true}}}
        ]
      }
    ]
  },
  "REQ-0008": {
    "text": "Труба — свойство всей линии (линейного водотока): при hidden_share ≥ 0.8 вид становится culvert и вода невидима; при hidden_share < 0.8 поверхностное русло (river/stream/canal) не становится трубой и остаётся видимым.",
    "source": "README.md, таблица «Вода», строка «Скрытая вода»; src/geosite/water.py::measure_feature",
    "claims": [
      {
        "id": "C1",
        "text": "Для линейного объекта kind и visible согласованы с hidden_share по правилу «труба — свойство всей линии».",
        "expect": [
          {"none": {"detail.hidden_state_mismatch": {"eq": true}}}
        ]
      }
    ]
  },
  "REQ-0009": {
    "text": "Контур водоёма получает только поля водоёма: площадь, положение участка и ближайшую точку; полей русла — входа/выхода, изгиба, петли, течения, врат и приливности — у него нет.",
    "source": "src/geosite/water.py::_measure_waterbody, E-018",
    "claims": [
      {
        "id": "C1",
        "text": "У площадного объекта речные поля отсутствуют, а площадь и site_inside заполнены для замкнутого контура.",
        "expect": [
          {"match": {"event": "WATER.MEASURE_FEATURE"}, "min": 1},
          {"none": {"detail.area_has_river_fields": {"eq": true}}},
          {"none": {"detail.area_shape_bad": {"eq": true}}}
        ]
      }
    ]
  },
  "REQ-0010": {
    "text": "Петля ставится только при ratio ≥ 3, повороте ≥ 180° и площади кольца ≥ 0.05·gap²; site_position находится среди inside / outside_convex / outside_concave; уверенность берётся из допустимого набора.",
    "source": "README.md, строка «Петля или изгиб»; src/geosite/water.py::_detect_loop, loop_confidence",
    "claims": [
      {
        "id": "C1",
        "text": "Флаг is_loop согласуется с порогами, положение участка и уверенность допустимы.",
        "expect": [
          {"match": {"event": "WATER.LOOP"}, "min": 1},
          {"none": {"detail.bad_loop_threshold": {"eq": true}}},
          {"none": {"detail.bad_loop_position": {"eq": true}}},
          {"none": {"detail.bad_loop_confidence": {"eq": true}}}
        ]
      }
    ]
  },
  "REQ-0011": {
    "text": "Слияния возвращаются с неотрицательным расстоянием в пределах радиуса, допустимым типом, отсортированы по возрастанию расстояния и ограничены max_per_line; в итоговых metric.confluences близкие дубли одной пары схлопнуты.",
    "source": "README.md, строка «Слияния»; src/geosite/water.py::find_confluences, _dedupe_confluences",
    "claims": [
      {
        "id": "C1",
        "text": "Сырые списки слияний отсортированы по возрастанию, ограничены, расстояния и типы корректны; в итоговых metric.confluences близких дублей нет.",
        "expect": [
          {"match": {"event": "WATER.CONFLUENCES"}, "min": 1},
          {"match": {"event": "WATER.MEASURE_WATER"}, "min": 1},
          {"none": {"detail.bad_confluence_sort": {"eq": true}}},
          {"none": {"detail.bad_confluence_cap": {"eq": true}}},
          {"none": {"detail.bad_confluence_bounds": {"eq": true}}},
          {"none": {"detail.bad_confluence_kind": {"eq": true}}},
          {"none": {"detail.bad_measure_confluence_duplicate": {"eq": true}}}
        ]
      }
    ]
  },
  "REQ-0012": {
    "text": "Вход русла в водоём пишется отдельно как waterbody_links с типом enters_waterbody, расстоянием в пределах радиуса и именем/идентификатором водоёма.",
    "source": "README.md: вход русла в водоём пишется в waterbody_links; src/geosite/water.py::find_waterbody_links",
    "claims": [
      {
        "id": "C1",
        "text": "Все записи waterbody_links имеют корректный тип, водоём и расстояние.",
        "expect": [
          {"match": {"event": "WATER.LINKS"}, "min": 1},
          {"none": {"detail.bad_waterbody_link": {"eq": true}}}
        ]
      }
    ]
  },
  "REQ-0013": {
    "text": "Склейка рек даёт уникальные uid, hidden_share в [0,1] и допустимый вид линии.",
    "source": "src/geosite/water.py::merge_by_name, MergedLine",
    "claims": [
      {
        "id": "C1",
        "text": "uid линий уникальны, доля скрытого участка нормирована, вид относится к известным видам.",
        "expect": [
          {"match": {"event": "WATER.MERGE"}, "min": 1},
          {"none": {"detail.bad_merge_uid": {"eq": true}}},
          {"none": {"detail.bad_merge_hidden_share": {"eq": true}}},
          {"none": {"detail.bad_merge_kind": {"eq": true}}}
        ]
      }
    ]
  },
  "REQ-0014": {
    "text": "В итоговом списке воды одна именованная река одного вида геометрии даёт одну запись; на объект пишется не более четырёх ближайших слияний и четырёх входов в водоёмы.",
    "source": "README.md: у реки одна запись; src/geosite/water.py::measure_water/_one_entry_per_name",
    "claims": [
      {
        "id": "C1",
        "text": "Нет дублей «имя + geom», а списки слияний и links ограничены четырьмя.",
        "expect": [
          {"match": {"event": "WATER.MEASURE_WATER"}, "min": 1},
          {"none": {"detail.bad_measure_duplicate": {"eq": true}}},
          {"none": {"detail.bad_measure_cap": {"eq": true}}}
        ]
      }
    ]
  },
  "REQ-0015": {
    "text": "Эвристические поля несут парную уверенность; приливная река выбирает направление по правилу 2.",
    "source": "docs/calc/invariants.md, I-10; README.md: приливная река — решает OSM",
    "claims": [
      {
        "id": "C1",
        "text": "При наличии flow_chosen есть flow_confidence; при наличии closure_index или enclosure есть closure_confidence; приливная river/stream имеет flow_rule = 2.",
        "expect": [
          {"none": {"detail.bad_flow_conf_missing": {"eq": true}}},
          {"none": {"detail.bad_mouth_conf_missing": {"eq": true}}},
          {"none": {"detail.bad_tidal_rule": {"eq": true}}}
        ]
      }
    ]
  }
}
>>>
<<<FILE provers.py
from __future__ import annotations

import math

import numpy as np

from probe import emit


def _arr(value):
    return np.asarray(value, dtype=float)


def _to_utm(coords, epsg):
    from pyproj import Transformer

    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{int(epsg)}", always_xy=True)
    lons = [float(c[0]) for c in coords]
    lats = [float(c[1]) for c in coords]
    xs, ys = tr.transform(lons, lats)
    return np.column_stack([xs, ys])


def _exact_circle_intersections(pts, radius):
    pts = _arr(pts)
    out = []
    for i in range(len(pts) - 1):
        p = pts[i]
        d = pts[i + 1] - p
        a = float(np.dot(d, d))
        if a < 1e-18:
            continue
        b = 2.0 * float(np.dot(p, d))
        c = float(np.dot(p, p) - radius * radius)
        disc = b * b - 4.0 * a * c
        if disc < -1e-8:
            continue
        disc = max(0.0, disc)
        root = math.sqrt(disc)
        roots = [(-b - root) / (2.0 * a)]
        other = (-b + root) / (2.0 * a)
        if abs(other - roots[0]) > 1e-10:
            roots.append(other)
        for t in sorted(roots):
            if -1e-9 <= t <= 1.0 + 1e-9:
                tt = min(1.0, max(0.0, t))
                out.append(p + d * tt)
    return out


def _segment_inside_length(p, q, radius):
    p = _arr(p)
    q = _arr(q)
    d = q - p
    a = float(np.dot(d, d))
    if a < 1e-18:
        return 0.0
    length = math.sqrt(a)
    b = 2.0 * float(np.dot(p, d))
    c = float(np.dot(p, p) - radius * radius)
    disc = b * b - 4.0 * a * c
    if disc < -1e-8:
        return length if c <= 0.0 else 0.0
    disc = max(0.0, disc)
    root = math.sqrt(disc)
    t1 = (-b - root) / (2.0 * a)
    t2 = (-b + root) / (2.0 * a)
    lo = max(0.0, min(t1, t2))
    hi = min(1.0, max(t1, t2))
    if hi <= lo:
        return 0.0
    return (hi - lo) * length


def _inside_length(pts, radius):
    pts = _arr(pts)
    if len(pts) < 2:
        return 0.0
    total = 0.0
    for a, b in zip(pts[:-1], pts[1:]):
        total += _segment_inside_length(a, b, radius)
    return total


def _is_nan(value):
    try:
        return math.isnan(float(value))
    except (TypeError, ValueError):
        return True


def _independent_los(grid, start, end, *, eye_m=2.0, step_m=50.0):
    start = _arr(start)
    end = _arr(end)
    dx, dy = float(end[0] - start[0]), float(end[1] - start[1])
    length = math.hypot(dx, dy)
    if length < 1.0:
        return True
    z0 = grid.point_value(float(start[0]), float(start[1]))
    z1 = grid.point_value(float(end[0]), float(end[1]))
    if _is_nan(z0) or _is_nan(z1):
        return None
    h0, h1 = float(z0) + eye_m, float(z1) + 0.5
    n = max(2, int(length / step_m))
    for k in range(1, n):
        t = k / n
        z = grid.point_value(float(start[0]) + dx * t, float(start[1]) + dy * t)
        if _is_nan(z):
            continue
        if float(z) > h0 + (h1 - h0) * t + 1.0:
            return False
    return True


def _metric_get(obj, name, default=None):
    if isinstance(obj, dict):
        return obj.get(name, default)
    return getattr(obj, name, default)


def prove_water_mouth(args, result):
    if result is None:
        emit("WATER.MOUTH", req=["REQ-0001"], detail={"result_none": True})
        return

    capped = result.get("capped_sides")
    width_capped = bool(result.get("width_capped"))
    ci = result.get("closure_index")
    enc = result.get("enclosure")
    reason = result.get("closure_reason")
    lh = result.get("left_hill_m")
    rh = result.get("right_hill_m")
    width = result.get("width_m")
    conf = result.get("closure_confidence")

    bad_cap_state = capped not in (0, 1, 2) or width_capped != (capped > 0)
    bad_flat_state = capped == 2 and not (ci is None and reason == "flat_valley")
    bad_index_range = ci is not None and not (0.0 <= float(ci) <= 1.0)

    bad_formula = False
    if enc is not None:
        if width is None or float(width) <= 0.0 or lh is None or rh is None:
            bad_formula = True
        else:
            expected_enc = (float(lh) + float(rh)) / float(width)
            if abs(float(enc) - expected_enc) > max(0.002, abs(expected_enc) * 0.005):
                bad_formula = True
            if ci is not None:
                expected_ci = expected_enc / (1.0 + expected_enc)
                if abs(float(ci) - expected_ci) > 0.003:
                    bad_formula = True
    if ci is not None and enc is None:
        bad_formula = True

    if capped and capped > 0:
        expected_conf = "low"
    elif enc is not None and float(enc) < 0.05:
        expected_conf = "low"
    elif enc is not None and float(enc) >= 0.2:
        expected_conf = "high"
    else:
        expected_conf = "medium"
    bad_confidence = conf != expected_conf

    flat_ok = (
        capped == 2
        and ci is None
        and reason == "flat_valley"
        and width_capped is True
        and conf == "low"
    )
    v_ok = ci is not None and float(ci) >= 0.7 and not width_capped

    emit(
        "WATER.MOUTH",
        req=["REQ-0001"],
        detail={
            "bad_cap_state": bool(bad_cap_state),
            "bad_flat_state": bool(bad_flat_state),
            "bad_index_range": bool(bad_index_range),
            "bad_formula": bool(bad_formula),
            "bad_confidence": bool(bad_confidence),
            "flat_valley_ok": bool(flat_ok),
            "v_valley_ok": bool(v_ok),
        },
    )


def prove_measure_feature(args, result):
    if result is None:
        emit("WATER.MEASURE_FEATURE", req=["REQ-0002", "REQ-0003", "REQ-0007", "REQ-0008", "REQ-0009", "REQ-0015"],
             detail={"result_none": True})
        return

    feature = args.get("feature")
    grid = args.get("grid")
    site_xy = args.get("site_xy")
    epsg = args.get("epsg")
    meso_radius = args.get("meso_radius_m", 8000.0)

    geom = _metric_get(result, "geom", "line")
    visible = _metric_get(result, "visible")
    hidden_share = _metric_get(result, "hidden_share")
    kind = _metric_get(result, "kind")
    in_m = _metric_get(result, "in_mountain")
    out_m = _metric_get(result, "out_mountain")
    length_2km = _metric_get(result, "length_2km_m")
    flow_chosen = _metric_get(result, "flow_chosen")
    flow_conf = _metric_get(result, "flow_confidence")
    same_reason = _metric_get(result, "same_mountain_reason")
    mouth = _metric_get(result, "water_mouth")
    outflow_visible = _metric_get(result, "outflow_visible")

    no_circle_has_flow_fields = bool(
        length_2km is not None
        and float(length_2km) <= 0.0
        and (in_m is not None or out_m is not None or flow_chosen is not None or flow_conf is not None)
    )

    visibility_mismatch = False
    if grid is not None and mouth is not None and feature is not None and site_xy is not None and epsg is not None:
        try:
            coords = list(getattr(feature, "coords", []) or [])
            if len(coords) >= 2:
                site_abs = _arr(site_xy)
                pts = _to_utm(coords, epsg) - site_abs
                cross = _exact_circle_intersections(pts, float(meso_radius))
                if cross:
                    if flow_chosen == "downstream_toward_start":
                        exit_rel = cross[0]
                    else:
                        exit_rel = cross[-1]
                    exit_abs = site_abs + _arr(exit_rel)
                    expected = _independent_los(grid, site_abs, exit_abs)
                    if expected is not None:
                        if outflow_visible is None or bool(outflow_visible) != bool(expected):
                            visibility_mismatch = True
        except Exception:
            pass

    # «Труба — свойство всей линии»: правило про culvert относится к линейным водотокам.
    # Контур водоёма (geom == "area") своих речных полей не получает (E-018), и вид у него —
    # вид водоёма (lake / dock / sea), а не culvert, поэтому это правило к нему не применяем.
    hidden_state_mismatch = False
    if geom == "line" and hidden_share is not None:
        share = float(hidden_share)
        if share >= 0.8:
            if kind != "culvert" or visible is not False:
                hidden_state_mismatch = True
        elif getattr(feature, "kind", None) in {"river", "stream", "canal"}:
            if kind == "culvert" or visible is not True:
                hidden_state_mismatch = True

    area_has_river_fields = False
    area_shape_bad = False
    if geom == "area":
        river_values = [
            _metric_get(result, "in_mountain"),
            _metric_get(result, "out_mountain"),
            _metric_get(result, "bend"),
            _metric_get(result, "bend_kind"),
            _metric_get(result, "curvature_radius_m"),
            _metric_get(result, "straight_at_site"),
            _metric_get(result, "water_mouth"),
            _metric_get(result, "outflow_visible"),
            _metric_get(result, "flow_chosen"),
            _metric_get(result, "flow_rule"),
            _metric_get(result, "flow_confidence"),
            _metric_get(result, "tidal"),
            _metric_get(result, "loop"),
        ]
        area_has_river_fields = any(value is not None for value in river_values)
        try:
            coords = list(getattr(feature, "coords", []) or [])
            closed = len(coords) >= 4 and coords[0] == coords[-1]
            if closed:
                area_m2 = _metric_get(result, "area_m2")
                inside = _metric_get(result, "site_inside")
                if area_m2 is None or float(area_m2) < 0.0 or not isinstance(inside, bool):
                    area_shape_bad = True
        except Exception:
            pass

    bad_same_mountain_no_reason = bool(
        geom == "line"
        and visible is True
        and in_m is not None
        and in_m == out_m
        and length_2km is not None
        and float(length_2km) > 0.0
        and same_reason is None
    )

    bad_short_tangent_confidence = bool(
        same_reason in {"короткий кусок", "касательная"}
        and getattr(feature, "kind", None) in {"river", "stream"}
        and flow_chosen is not None
        and flow_conf != "low"
    )

    bad_reason_hidden = bool(geom == "line" and visible is False and same_reason is not None)

    bad_flow_conf_missing = flow_chosen is not None and flow_conf not in {"low", "medium", "high"}

    bad_mouth_conf_missing = False
    if mouth is not None and (mouth.get("closure_index") is not None or mouth.get("enclosure") is not None):
        bad_mouth_conf_missing = mouth.get("closure_confidence") not in {"low", "medium", "high"}

    bad_tidal_rule = bool(
        _metric_get(result, "tidal") is True
        and kind in {"river", "stream"}
        and _metric_get(result, "flow_rule") != 2
    )

    emit(
        "WATER.MEASURE_FEATURE",
        req=["REQ-0002", "REQ-0003", "REQ-0007", "REQ-0008", "REQ-0009", "REQ-0015"],
        detail={
            "visibility_mismatch": bool(visibility_mismatch),
            "no_circle_has_flow_fields": bool(no_circle_has_flow_fields),
            "hidden_state_mismatch": bool(hidden_state_mismatch),
            "area_has_river_fields": bool(area_has_river_fields),
            "area_shape_bad": bool(area_shape_bad),
            "bad_same_mountain_no_reason": bool(bad_same_mountain_no_reason),
            "bad_short_tangent_confidence": bool(bad_short_tangent_confidence),
            "bad_reason_hidden": bool(bad_reason_hidden),
            "bad_flow_conf_missing": bool(bad_flow_conf_missing),
            "bad_mouth_conf_missing": bool(bad_mouth_conf_missing),
            "bad_tidal_rule": bool(bad_tidal_rule),
        },
    )


def prove_coverage(args, result):
    coords = args.get("coords")
    site_xy = args.get("site_xy")
    epsg = args.get("epsg")
    radius = float(args.get("radius_m", 2000.0))
    expected = None
    try:
        if not coords or len(coords) < 2 or site_xy is None or epsg is None:
            expected = 0.0
        else:
            pts = _to_utm(coords, epsg) - _arr(site_xy)
            expected = _inside_length(pts, radius)
    except Exception:
        expected = None
    mismatch = False
    if expected is not None and result is not None:
        mismatch = abs(float(result) - float(expected)) > 1.0
    emit(
        "WATER.COVERAGE",
        req=["REQ-0004"],
        detail={"coverage_mismatch": bool(mismatch), "expected": expected, "result": result},
    )


def prove_crossings(args, result):
    pts = args.get("pts")
    radius = float(args.get("radius", args.get("radius_m", 0.0)))
    expected = []
    try:
        if pts is not None and radius > 0.0:
            expected = _exact_circle_intersections(pts, radius)
    except Exception:
        expected = []
    missed = bool(len(expected) > 0 and len(result or []) == 0)
    emit(
        "WATER.CROSSINGS",
        req=["REQ-0005"],
        detail={"crossing_missed": missed, "expected_n": len(expected), "result_n": len(result or [])},
    )


def prove_clip(args, result):
    pts = args.get("pts")
    limit = float(args.get("limit_m", 0.0))
    pieces = result or []
    outside = False
    for piece in pieces:
        try:
            arr = _arr(piece)
            if len(arr):
                if float(np.max(np.hypot(arr[:, 0], arr[:, 1]))) > limit + 1e-3:
                    outside = True
                    break
        except Exception:
            continue
    expected_len = 0.0
    try:
        if pts is not None and limit > 0.0:
            expected_len = _inside_length(pts, limit)
    except Exception:
        expected_len = 0.0
    missed = bool(expected_len > 1.0 and len(pieces) == 0)
    emit(
        "WATER.CLIP",
        req=["REQ-0006"],
        detail={"clip_outside": bool(outside), "clip_missed": missed, "expected_inside_len": expected_len},
    )


def prove_loop(args, result):
    if result is None:
        emit("WATER.LOOP", req=["REQ-0010"], detail={"result_none": True})
        return

    ratio = float(result.get("ratio", 0.0))
    turn = float(result.get("turn_deg", 0.0))
    area_k = float(result.get("area_k", 0.0))
    is_loop = bool(result.get("is_loop"))
    position = result.get("site_position")
    confidence = result.get("confidence")
    margin = result.get("margin")

    bad_threshold = False
    if is_loop:
        if ratio < 2.99 or turn < 179.0 or area_k < 0.049:
            bad_threshold = True
    else:
        if ratio > 3.05 and turn > 185.0 and area_k > 0.055:
            bad_threshold = True

    bad_position = position not in {"inside", "outside_convex", "outside_concave"}
    bad_confidence = (
        confidence not in {"low", "medium", "high"}
        or not isinstance(margin, dict)
        or not {"ratio", "turn", "area"}.issubset(set(margin))
    )
    emit(
        "WATER.LOOP",
        req=["REQ-0010"],
        detail={
            "bad_loop_threshold": bool(bad_threshold),
            "bad_loop_position": bool(bad_position),
            "bad_loop_confidence": bool(bad_confidence),
        },
    )


def prove_confluences(args, result):
    if not isinstance(result, dict):
        emit("WATER.CONFLUENCES", req=["REQ-0011"], detail={})
        return

    radius = float(args.get("radius_m", 8000.0))
    max_per_line = int(args.get("max_per_line", 5))

    bad_sort = bad_cap = bad_bounds = bad_kind = False
    allowed = {"culvert_outfall", "canal_junction", "confluence"}
    for items in result.values():
        if len(items) > max_per_line:
            bad_cap = True
        dists = [float(item.get("dist_m")) for item in items]
        # список обязан идти по возрастанию расстояния: следующий не меньше предыдущего
        if any(b < a - 1e-9 for a, b in zip(dists, dists[1:])):
            bad_sort = True
        for item in items:
            dist = float(item.get("dist_m"))
            if dist < 0.0 or dist > radius + 0.2:
                bad_bounds = True
            if item.get("kind") not in allowed:
                bad_kind = True

    emit(
        "WATER.CONFLUENCES",
        req=["REQ-0011"],
        detail={
            "bad_confluence_sort": bool(bad_sort),
            "bad_confluence_cap": bool(bad_cap),
            "bad_confluence_bounds": bool(bad_bounds),
            "bad_confluence_kind": bool(bad_kind),
        },
    )


def prove_links(args, result):
    if not isinstance(result, dict):
        emit("WATER.LINKS", req=["REQ-0012"], detail={})
        return
    radius = float(args.get("radius_m", 8000.0))
    bad = False
    for items in result.values():
        for item in items:
            if (
                item.get("kind") != "enters_waterbody"
                or item.get("water") in (None, "")
                or float(item.get("dist_m", -1.0)) < 0.0
                or float(item.get("dist_m", 1e18)) > radius + 0.2
            ):
                bad = True
    emit("WATER.LINKS", req=["REQ-0012"], detail={"bad_waterbody_link": bool(bad)})


def prove_merge(args, result):
    lines = result or []
    uids = [getattr(line, "uid", None) for line in lines]
    bad_uid = len(uids) != len(set(uids))
    bad_hidden = False
    bad_kind = False
    allowed = {"river", "stream", "canal", "lake", "sea", "dock"}
    for line in lines:
        share = getattr(line, "hidden_share", None)
        if share is not None and not (0.0 <= float(share) <= 1.0):
            bad_hidden = True
        if getattr(line, "kind", None) not in allowed:
            bad_kind = True
    emit(
        "WATER.MERGE",
        req=["REQ-0013"],
        detail={
            "bad_merge_uid": bool(bad_uid),
            "bad_merge_hidden_share": bool(bad_hidden),
            "bad_merge_kind": bool(bad_kind),
        },
    )


def prove_measure_water(args, result):
    metrics = result or []
    bad_duplicate = False
    bad_cap = False
    bad_measure_confluence_duplicate = False
    try:
        from geosite import hydronym

        seen = set()
        for metric in metrics:
            name = getattr(metric, "name", None)
            geom = getattr(metric, "geom", "line")
            if name:
                key = (hydronym.normalize_name(name), geom)
                if key in seen:
                    bad_duplicate = True
                seen.add(key)
            confluences = getattr(metric, "confluences", []) or []
            links = getattr(metric, "waterbody_links", []) or []
            if len(confluences) > 4 or len(links) > 4:
                bad_cap = True
            # Итоговые слияния уже прошли _dedupe_confluences; здесь и проверяем их
            # на близкие дубли одной пары.
            for i in range(len(confluences)):
                for j in range(i + 1, len(confluences)):
                    a, b = confluences[i], confluences[j]
                    if (
                        a.get("with") == b.get("with")
                        and abs(float(a.get("dist_m", 0.0)) - float(b.get("dist_m", 0.0))) <= 50.0
                    ):
                        bad_measure_confluence_duplicate = True
    except Exception:
        pass
    emit(
        "WATER.MEASURE_WATER",
        req=["REQ-0011", "REQ-0014"],
        detail={
            "bad_measure_duplicate": bool(bad_duplicate),
            "bad_measure_cap": bool(bad_cap),
            "bad_measure_confluence_duplicate": bool(bad_measure_confluence_duplicate),
        },
    )


PROVE = {
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:_coverage_m": prove_coverage,
    "geosite.water:_crossings_with_circle": prove_crossings,
    "geosite.water:clip_near": prove_clip,
    "geosite.water:_detect_loop": prove_loop,
    "geosite.water:find_confluences": prove_confluences,
    "geosite.water:find_waterbody_links": prove_links,
    "geosite.water:merge_by_name": prove_merge,
    "geosite.water:measure_water": prove_measure_water,
}
>>>
<<<FILE test_scenario.py
from __future__ import annotations

import numpy as np
from affine import Affine
from pyproj import Transformer

from geosite import water
from geosite.dem import DemGrid
from geosite.water import MergedLine


def _coords_from_relative(lat, lon, epsg, rel_points):
    fwd = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    inv = Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
    x0, y0 = fwd.transform(lon, lat)
    coords = []
    for dx, dy in rel_points:
        lo, la = inv.transform(x0 + dx, y0 + dy)
        coords.append((lo, la))
    return x0, y0, coords


def _line(coords, *, name="Test", kind="river", geom="line", hidden_share=0.0):
    return MergedLine(
        key=f"osm-{name}-{kind}",
        name=name,
        kind=kind,
        coords=coords,
        ways=1,
        hidden=False,
        hidden_share=hidden_share,
        uid=f"test-{name}",
        tags={"waterway": kind, "name": name},
        geom=geom,
    )


def test_scenario_river_outside_two_km_but_inside_eight_km():
    lat, lon, epsg = 51.5, -0.1, 32630
    x0, y0, coords = _coords_from_relative(
        lat, lon, epsg, [(1500.0, 2600.0), (2600.0, 1500.0)]
    )
    metric = _line(coords, name="Outside2km")
    water.measure_feature(
        metric,
        site_xy=np.array([x0, y0]),
        lat=lat,
        lon=lon,
        epsg=epsg,
        grid=None,
    )


def test_scenario_visibility_must_start_at_site():
    epsg = 32631
    inv = Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
    fwd = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    lon, lat = inv.transform(5000.0, 5000.0)
    x0, y0 = fwd.transform(lon, lat)

    res = 100.0
    n = 250
    left = x0 - 10000.0
    top = y0 + 10000.0
    cols = np.arange(n)
    rows = np.arange(n)
    xs = left + (cols + 0.5) * res
    ys = top - (rows + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    data = np.zeros_like(xx, dtype="float32")

    hill_x, hill_y = x0 + 4000.0, y0
    hill = (xx - hill_x) ** 2 + (yy - hill_y) ** 2 <= 300.0 ** 2
    data[hill] += 100.0

    exit_x = x0 + 8000.0
    for bank_y in (y0 - 1000.0, y0 + 1000.0):
        bank = (xx - exit_x) ** 2 + (yy - bank_y) ** 2 <= 200.0 ** 2
        data[bank] += 60.0

    grid = DemGrid(
        data,
        Affine(res, 0.0, left, 0.0, -res, top),
        f"EPSG:{epsg}",
        res,
    )

    _, _, coords = _coords_from_relative(
        lat, lon, epsg, [(float(x), 0.0) for x in np.arange(0.0, 9001.0, 500.0)]
    )
    metric = _line(coords, name="VisRiver")
    water.measure_feature(
        metric,
        site_xy=np.array([x0, y0]),
        lat=lat,
        lon=lon,
        epsg=epsg,
        grid=grid,
    )


def test_scenario_short_course_reason_and_confidence():
    lat, lon, epsg = 51.5, -0.1, 32630
    x0, y0, coords = _coords_from_relative(
        lat, lon, epsg, [(1000.0, 0.0), (1200.0, 0.0)]
    )
    metric = _line(coords, name="Short")
    water.measure_feature(
        metric,
        site_xy=np.array([x0, y0]),
        lat=lat,
        lon=lon,
        epsg=epsg,
        grid=None,
    )


def test_scenario_area_has_no_river_fields():
    lat, lon, epsg = 51.5, -0.1, 32630
    ring_rel = [(100.0, 100.0), (300.0, 100.0), (300.0, 300.0), (100.0, 300.0), (100.0, 100.0)]
    x0, y0, coords = _coords_from_relative(lat, lon, epsg, ring_rel)
    metric = _line(coords, name="Pond", kind="lake", geom="area")
    water.measure_feature(
        metric,
        site_xy=np.array([x0, y0]),
        lat=lat,
        lon=lon,
        epsg=epsg,
        grid=None,
    )


def test_scenario_circle_geometry_discretization():
    water._crossings_with_circle(
        np.array([[-3000.0, 0.0], [3000.0, 0.0]]),
        2000.0,
    )

    lat, lon, epsg = 51.5, -0.1, 32630
    x0, y0, coords = _coords_from_relative(
        lat, lon, epsg, [(-3000.0, 0.0), (3000.0, 0.0)]
    )
    water._coverage_m(coords, np.array([x0, y0]), epsg, 2000.0)

    water.clip_near(
        np.array([[-20000.0, 0.0], [20000.0, 0.0]]),
        12000.0,
    )
>>>
<<<FILE bugs.json
{
  "REQ-0002#C1": "В measure_feature видимость ухода воды считается вызовом _line_of_sight(grid, np.zeros(2), ...), то есть из начала координат, тогда как конец и сетка заданы в абсолютных UTM-координатах. Нужно начинать из site_xy (положения участка); иначе outflow_visible считается не из точки участка и может быть None либо противоположным истинному.",
  "REQ-0003#C1": "Очистка in_mountain/out_mountain/flow_chosen при length_2km_m = 0 выполняется только внутри ветви in_m == out_m. Если русло вне круга 2 км, а азимуты его концов попадают в разные горы, условие не срабатывает, и пакет всё равно получает вход/выход и выбранное течение, хотя в круге воды нет.",
  "REQ-0004#C1": "Функция _coverage_m суммирует полную длину отрезков, у которых середина попала в круг. Для отрезка, пересекающего круг, это не длина его части внутри круга: например, отрезок от -3000 до +3000 м при радиусе 2000 м даёт 6000 м вместо 4000 м.",
  "REQ-0005#C1": "Функция _crossings_with_circle пропускает отрезок, если оба его конца лежат по одну сторону от окружности, даже когда отрезок пересекает круг. Отрезок от -3000 до +3000 м при радиусе 2000 м возвращает пустой список вместо двух пересечений.",
  "REQ-0006#C1": "clip_near проверяет только нахождение концов отрезка в круге и не находит отрезок, оба конца которого вне круга, а сам он проходит через круг. Такой кусок теряется целиком."
}
>>>

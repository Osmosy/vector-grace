<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 15527, "completion_tokens": 65595, "total_tokens": 81122, "prompt_tokens_details": {"cached_tokens": 256}, "completion_tokens_details": {"reasoning_tokens": 55596}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.08329684, "allowance": 0.0499781, "tokens": {"input": 15271, "output": 65595, "reasoning": 55596, "cache_read": 256, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Скрытая вода: объекты с tunnel=culvert, covered=yes/culvert или location=underground считаются скрытой водой, а измеренный водоток получает kind=culvert.",
    "source": "README.md, раздел «Вода», строка «Скрытая вода»; geosite.water.is_hidden, docstring",
    "claims": [
      {
        "id": "C1",
        "text": "is_hidden возвращает true для culvert/covered/underground и false для обычного водотока.",
        "expect": [
          {"match": {"event": "WATER.HIDDEN", "detail.case": "tunnel", "detail.hidden": true}, "min": 1},
          {"match": {"event": "WATER.HIDDEN", "detail.case": "covered", "detail.hidden": true}, "min": 1},
          {"match": {"event": "WATER.HIDDEN", "detail.case": "underground", "detail.hidden": true}, "min": 1},
          {"match": {"event": "WATER.HIDDEN", "detail.case": "ordinary", "detail.hidden": false}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "У скрытого водотока пользовательское поле kind равно culvert.",
        "expect": [
          {"match": {"event": "WATER.FEATURE", "detail.case": "SC_CULVERT", "detail.kind": "culvert"}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "Разрезанная в OSM река склеивается по имени: подряд идущие куски сшиваются по ближайшим концам, если разрыв не больше допустимого; далёкие куски, разные имена и анонимные куски не склеиваются.",
    "source": "README.md, раздел «Вода»; geosite.water.merge_by_name, docstring",
    "claims": [
      {
        "id": "C1",
        "text": "Два соседних куска одного имени соединяются в одну линию из всех точек.",
        "expect": [
          {"match": {"event": "WATER.MERGE", "detail.case": "contig", "detail.output_count": 1, "detail.first_ways": 2, "detail.first_coords": 4}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Далеко разнесённые куски, куски с разными именами и анонимные куски остаются раздельными.",
        "expect": [
          {"match": {"event": "WATER.MERGE", "detail.case": "far", "detail.output_count": 2}, "min": 1},
          {"match": {"event": "WATER.MERGE", "detail.case": "diff", "detail.output_count": 2}, "min": 1},
          {"match": {"event": "WATER.MERGE", "detail.case": "anon", "detail.output_count": 2}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "Кусок, примыкающий к началу уже выбранной цепочки, также присоединяется к ней, а не остаётся отдельной линией.",
        "expect": [
          {"match": {"event": "WATER.MERGE", "detail.case": "start", "detail.output_count": 1}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "Пользовательские поля участка измеряют ближайшее расстояние до ломаной русла, сторону изгиба относительно центра кривизны и радиус кривизны; прямой участок имеет радиус больше 5 км или неопределимую кривизну.",
    "source": "README.md, таблица «Что считается по каждой воде»; geosite.water.measure_feature",
    "claims": [
      {
        "id": "C1",
        "text": "Для прямой линии в 500 м от участка nearest_m равно примерно 500, участок прямой и straight_at_site=true.",
        "expect": [
          {"match": {"event": "WATER.FEATURE", "detail.case": "SC_STRAIGHT", "detail.nearest_m": {"gte": 499}, "detail.straight_at_site": true, "detail.bend_kind": "straight"}, "min": 1},
          {"match": {"event": "WATER.FEATURE", "detail.case": "SC_STRAIGHT", "detail.nearest_m": {"lte": 501}}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Участок внутри дуги получает inner, снаружи — outer, а радиус кривизны соответствует геометрии дуги.",
        "expect": [
          {"match": {"event": "WATER.FEATURE", "detail.case": "SC_BEND_INNER", "detail.bend": "inner", "detail.curvature_radius_m": {"gte": 550}, "detail.straight_at_site": false}, "min": 1},
          {"match": {"event": "WATER.FEATURE", "detail.case": "SC_BEND_INNER", "detail.curvature_radius_m": {"lte": 650}}, "min": 1},
          {"match": {"event": "WATER.FEATURE", "detail.case": "SC_BEND_OUTER", "detail.bend": "outer", "detail.curvature_radius_m": {"gte": 450}, "detail.straight_at_site": false}, "min": 1},
          {"match": {"event": "WATER.FEATURE", "detail.case": "SC_BEND_OUTER", "detail.curvature_radius_m": {"lte": 550}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "Вход и выход воды из круга 2 км определяются пересечениями ломаной русла с окружностью, после чего их азимуты переводятся в горы 來水 и 去水.",
    "source": "README.md, раздел «Вода», строки «來水 / 去水»; geosite.water._crossings_with_circle, docstring",
    "claims": [
      {
        "id": "C1",
        "text": "Отрезок с обоими концами вне круга, но проходящий хордой через круг радиуса 2000 м, даёт две точки пересечения.",
        "expect": [
          {"match": {"event": "WATER.CROSS.CHORD", "detail.actual_count": 2}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Для такой хорды in_mountain и out_mountain соответствуют азимутам истинных точек входа и выхода на круге 2 км, а не концам ломаной.",
        "expect": [
          {"match": {"event": "WATER.CHORD.FEATURE", "detail.mountains_ok": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "Соглашение OSM с рельефом измеряется как доля кусков, где порядок отрисовки идёт вниз по высоте; при отсутствии рельефа доля не определяется.",
    "source": "README.md, таблица «Вода», строка «Соглашение OSM ↔ рельеф»; geosite.water.flow_convention_share, docstring",
    "claims": [
      {
        "id": "C1",
        "text": "Для двух кусков, один из которых идёт вниз, а другой вверх, возвращается 0.5.",
        "expect": [
          {"match": {"event": "WATER.FLOW_SHARE", "detail.has_sc": true, "detail.grid_present": true, "detail.share": 0.5}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Без рельефа возвращается None.",
        "expect": [
          {"match": {"event": "WATER.FLOW_SHARE", "detail.grid_present": false, "detail.share_is_none": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "Слияния разных водотоков измеряются как пересечения их линий с расстоянием до участка и горой; слияния в пределах рабочего радиуса должны попадать в результаты.",
    "source": "README.md, таблица «Вода», строка «Слияния»; geosite.water.find_confluences и measure_water",
    "claims": [
      {
        "id": "C1",
        "text": "Пересечение двух разных водотоков рядом с участком даёт записи с расстоянием и горой.",
        "expect": [
          {"match": {"event": "WATER.CONF.DIRECT", "detail.case": "near", "detail.total_hits": {"gt": 0}, "detail.min_dist": {"lt": 200}, "detail.has_mountain": true}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Слияние двух водотоков примерно в 5 км от участка при радиусе 8 км попадает в confluences обеих измеренных линий.",
        "expect": [
          {"match": {"event": "WATER.MEASURE.FAR", "detail.far_metric_count": {"gte": 2}, "detail.far_confluence_entries": {"gt": 0}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0007": {
    "text": "Водные врата измеряют ширину долины поперёк течения до подъёма борта, высоты бортов и замкнутость; при обоих упёршихся боках замкнутость не определяется и помечается flat_valley, а при упёршемся боку уверенность низкая.",
    "source": "README.md, строка «Водные врата»; geosite.water._water_mouth, docstring W1",
    "claims": [
      {
        "id": "C1",
        "text": "В V-образной долине ширина не упирается в предел, а closure_index высокий.",
        "expect": [
          {"match": {"event": "WATER.MOUTH", "detail.width_capped": false, "detail.closure_index": {"gte": 0.7}}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "На плоской равнине оба бока упираются в предел, closure_index отсутствует, причина flat_valley.",
        "expect": [
          {"match": {"event": "WATER.MOUTH", "detail.width_capped": true, "detail.capped_sides": 2, "detail.closure_reason": "flat_valley", "detail.closure_null": true}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "Если хотя бы один бок упёрся в предел, уверенность замкнутости помечается low.",
        "expect": [
          {"match": {"event": "WATER.MOUTH", "detail.capped_sides": {"gt": 0}, "detail.closure_confidence": "low"}, "min": 1}
        ]
      },
      {
        "id": "C4",
        "text": "Для определённой замкнутости closure_index вычисляется из enclosure как enclosure/(1+enclosure).",
        "expect": [
          {"match": {"event": "WATER.MOUTH", "detail.width_capped": false, "detail.formula_ok": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0008": {
    "text": "Видимость ухода воды определяется прямой видимостью по рельефу из точки участка с высотой глаза 2 м до точки выхода воды.",
    "source": "README.md, таблица «Вода», строка «Видимость ухода воды»; geosite.water._line_of_sight",
    "claims": [
      {
        "id": "C1",
        "text": "На ровной доступной поверхности между участком и точкой выхода воды outflow_visible равно true.",
        "expect": [
          {"match": {"event": "WATER.VISIBILITY", "detail.case": "SC_VIS", "detail.visibility_ok": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0009": {
    "text": "Излучина ищется как минимальный разрыв между частями русла, разнесёнными по длине не менее 1.5 км, с признаком нахождения участка внутри петли; также определяется, стоит ли участок между двумя ветвями русла.",
    "source": "README.md, строка «Излучина»; geosite.water._detect_loop и site_between_branches",
    "claims": [
      {
        "id": "C1",
        "text": "На U-образной ломаной находится петля с разрывом меньше 1100 м и длиной обхода больше 1500 м.",
        "expect": [
          {"match": {"event": "WATER.LOOP", "detail.n_points": 68, "detail.is_none": false, "detail.gap_m": {"lt": 1100}, "detail.along_m": {"gt": 1500}}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "На прямой ломаной петли нет.",
        "expect": [
          {"match": {"event": "WATER.LOOP", "detail.n_points": 100, "detail.is_none": true}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "Для замкнутой петли вокруг участка признак site_inside истинен.",
        "expect": [
          {"match": {"event": "WATER.LOOP", "detail.n_points": 240, "detail.is_none": false, "detail.site_inside": true}, "min": 1}
        ]
      },
      {
        "id": "C4",
        "text": "Участок между двумя ветвями даёт between=true, при одной ветви — false.",
        "expect": [
          {"match": {"event": "WATER.BRANCHES", "detail.n_points": 82, "detail.between": true}, "min": 1},
          {"match": {"event": "WATER.BRANCHES", "detail.n_points": 41, "detail.between": false}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0010": {
    "text": "Опубликованная в README формула closure_index: 1 − ширина/4 км.",
    "source": "README.md, таблица «Вода», строка «Водные врата» (отдельно от более нового описания W1 в water.py)",
    "claims": [
      {
        "id": "C1",
        "text": "Для водных врат с определённой шириной closure_index совпадает с 1 − width_m/4000.",
        "expect": [
          {"match": {"event": "WATER.MOUTH", "detail.width_capped": false, "detail.readme_formula_ok": true}, "min": 1}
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


def _arg(args, name, default=None, pos=None):
    if not isinstance(args, dict):
        return default
    if name in args:
        return args[name]
    kw = args.get("kwargs")
    if isinstance(kw, dict) and name in kw:
        return kw[name]
    if pos is not None:
        for key in (pos, str(pos)):
            if key in args:
                return args[key]
        seq = args.get("args")
        if isinstance(seq, (list, tuple)) and 0 <= pos < len(seq):
            return seq[pos]
        seq = args.get("positional")
        if isinstance(seq, (list, tuple)) and 0 <= pos < len(seq):
            return seq[pos]
    return default


def _num(value):
    if value is None:
        return None
    try:
        result = float(value)
    except (TypeError, ValueError):
        return None
    if math.isnan(result):
        return None
    return result


def _circle_crossings(pts: np.ndarray, radius: float) -> list[np.ndarray]:
    out: list[np.ndarray] = []
    for a, b in zip(pts[:-1], pts[1:]):
        d = b - a
        aa = float(np.dot(d, d))
        if aa < 1e-18:
            continue
        bb = 2.0 * float(np.dot(a, d))
        cc = float(np.dot(a, a) - radius * radius)
        disc = bb * bb - 4.0 * aa * cc
        if disc < -1e-9:
            continue
        disc = max(0.0, disc)
        root = math.sqrt(disc)
        t1 = (-bb - root) / (2.0 * aa)
        t2 = (-bb + root) / (2.0 * aa)
        for t in sorted((t1, t2)):
            if -1e-9 <= t <= 1.0 + 1e-9:
                p = a + d * t
                if not out or float(np.hypot(*(p - out[-1]))) > 1e-6:
                    out.append(p)
    return out


def prove_is_hidden(args, result):
    tags = _arg(args, "tags", {}, 0)
    if not isinstance(tags, dict):
        tags = {}
    if (tags.get("tunnel") or "").lower() == "culvert":
        case = "tunnel"
    elif (tags.get("covered") or "").lower() in {"yes", "culvert"}:
        case = "covered"
    elif (tags.get("location") or "").lower() == "underground":
        case = "underground"
    elif (tags.get("waterway") or "") == "river":
        case = "ordinary"
    else:
        case = "other"
    emit(
        "WATER.HIDDEN",
        req=["REQ-0001"],
        detail={"case": case, "hidden": bool(result)},
    )


def prove_crossings_with_circle(args, result):
    pts = _arg(args, "pts", None, 0)
    radius = _arg(args, "radius", None, 1)
    if pts is None or radius is None:
        return
    try:
        pts_np = np.asarray(pts, dtype=float)
        radius_f = float(radius)
    except (TypeError, ValueError):
        return
    if pts_np.ndim != 2 or pts_np.shape != (2, 2):
        return
    if abs(radius_f - 2000.0) > 1e-6:
        return
    if not (
        np.allclose(pts_np[0], [-3000.0, -1500.0], atol=2.0)
        and np.allclose(pts_np[1], [3000.0, -1500.0], atol=2.0)
    ):
        return
    expected = _circle_crossings(pts_np, radius_f)
    emit(
        "WATER.CROSS.CHORD",
        req=["REQ-0004"],
        detail={
            "actual_count": len(result) if result is not None else 0,
            "expected_count": len(expected),
        },
    )


def _mountain_for_point(point: np.ndarray) -> str | None:
    try:
        from geosite import geo

        bearing = geo.normalize_deg(math.degrees(math.atan2(float(point[0]), float(point[1]))))
        return geo.mountain_name(bearing)
    except Exception:
        return None


def prove_measure_feature(args, result):
    feature = _arg(args, "feature", None, 0)
    if feature is None:
        return
    name = getattr(feature, "name", None)
    if not isinstance(name, str) or not name.startswith("SC_"):
        return

    if name in {"SC_CULVERT", "SC_STRAIGHT", "SC_BEND_INNER", "SC_BEND_OUTER"}:
        emit(
            "WATER.FEATURE",
            req=["REQ-0001", "REQ-0003"],
            detail={
                "case": name,
                "kind": getattr(result, "kind", None),
                "nearest_m": _num(getattr(result, "nearest_m", None)),
                "bend": getattr(result, "bend", None),
                "curvature_radius_m": _num(getattr(result, "curvature_radius_m", None)),
                "straight_at_site": getattr(result, "straight_at_site", None),
                "bend_kind": getattr(result, "bend_kind", None),
            },
        )
        return

    if name == "SC_CHORD":
        actual_in = getattr(result, "in_mountain", None) if result is not None else None
        actual_out = getattr(result, "out_mountain", None) if result is not None else None
        expected_in = expected_out = None
        try:
            site_xy = _arg(args, "site_xy", None)
            epsg = _arg(args, "epsg", None)
            coords = getattr(feature, "coords", [])
            if site_xy is not None and epsg is not None and len(coords) >= 2:
                from pyproj import Transformer

                tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
                xs, ys = tr.transform([c[0] for c in coords], [c[1] for c in coords])
                site = np.asarray(site_xy, dtype=float)
                pts = np.column_stack([np.asarray(xs, dtype=float) - site[0],
                                       np.asarray(ys, dtype=float) - site[1]])
                crossings = _circle_crossings(pts, 2000.0)
                if len(crossings) >= 2:
                    expected_in = _mountain_for_point(crossings[0])
                    expected_out = _mountain_for_point(crossings[-1])
        except Exception:
            expected_in = expected_out = None
        ok = (
            expected_in is not None
            and expected_out is not None
            and actual_in == expected_in
            and actual_out == expected_out
        )
        emit(
            "WATER.CHORD.FEATURE",
            req=["REQ-0004"],
            detail={
                "case": name,
                "entry_actual": actual_in,
                "exit_actual": actual_out,
                "entry_expected": expected_in,
                "exit_expected": expected_out,
                "mountains_ok": bool(ok),
            },
        )
        return

    if name == "SC_VIS":
        vis = getattr(result, "outflow_visible", None) if result is not None else None
        emit(
            "WATER.VISIBILITY",
            req=["REQ-0008"],
            detail={
                "case": name,
                "outflow_visible": vis,
                "expected_visible": True,
                "visibility_ok": vis is True,
            },
        )


def prove_merge_by_name(args, result):
    features = _arg(args, "features", [], 0)
    if features is None:
        return
    features = list(features)
    names = [getattr(f, "name", None) for f in features]
    ids = [getattr(f, "osm_id", None) for f in features]

    if "SC_MERGE_START" in names:
        case = "start"
    elif "SC_MERGE_CONTIG" in names:
        case = "contig"
    elif "SC_MERGE_FAR" in names:
        case = "far"
    elif "SC_MERGE_DIFF_A" in names and "SC_MERGE_DIFF_B" in names:
        case = "diff"
    elif 8801 in ids and 8802 in ids:
        case = "anon"
    else:
        return

    merged = list(result) if result is not None else []
    first = merged[0] if merged else None
    emit(
        "WATER.MERGE",
        req=["REQ-0002"],
        detail={
            "case": case,
            "input_count": len(features),
            "output_count": len(merged),
            "first_ways": getattr(first, "ways", None),
            "first_coords": len(first.coords) if first is not None and hasattr(first, "coords") else None,
        },
    )


def prove_flow_convention_share(args, result):
    features = _arg(args, "features", [], 0)
    if features is None:
        return
    features = list(features)
    names = [getattr(f, "name", None) for f in features]
    if not any(isinstance(n, str) and n.startswith("SC_FLOW") for n in names):
        return
    grid = _arg(args, "grid", None, 1)
    emit(
        "WATER.FLOW_SHARE",
        req=["REQ-0005"],
        detail={
            "has_sc": True,
            "grid_present": grid is not None,
            "share": _num(result),
            "share_is_none": result is None,
            "feature_count": len(features),
        },
    )


def prove_water_mouth(args, result):
    if not isinstance(result, dict):
        return
    width = _num(result.get("width_m"))
    closure = _num(result.get("closure_index"))
    enclosure = _num(result.get("enclosure"))

    if closure is None:
        formula_ok = True
    elif enclosure is not None:
        formula_ok = abs(closure - enclosure / (1.0 + enclosure)) <= 0.002
    else:
        formula_ok = False

    readme_ok = False
    if closure is not None and width is not None:
        readme_expected = 1.0 - width / 4000.0
        readme_ok = abs(closure - readme_expected) <= 0.0015

    emit(
        "WATER.MOUTH",
        req=["REQ-0007", "REQ-0010"],
        detail={
            "width_m": width,
            "width_capped": bool(result.get("width_capped")),
            "capped_sides": int(result.get("capped_sides") or 0),
            "closure_index": closure,
            "closure_null": closure is None,
            "closure_reason": result.get("closure_reason"),
            "closure_confidence": result.get("closure_confidence"),
            "enclosure": enclosure,
            "formula_ok": bool(formula_ok),
            "readme_formula_ok": bool(readme_ok),
        },
    )


def prove_detect_loop(args, result):
    pts = _arg(args, "pts", None, 0)
    if pts is None:
        return
    try:
        n_points = len(pts)
    except TypeError:
        return
    detail = {"n_points": n_points, "is_none": result is None}
    if isinstance(result, dict):
        detail.update(
            {
                "gap_m": _num(result.get("gap_m")),
                "along_m": _num(result.get("along_m")),
                "ratio": _num(result.get("ratio")),
                "site_inside": result.get("site_inside"),
            }
        )
    emit("WATER.LOOP", req=["REQ-0009"], detail=detail)


def prove_site_between_branches(args, result):
    pts = _arg(args, "pts", None, 0)
    if pts is None or not isinstance(result, dict):
        return
    try:
        n_points = len(pts)
    except TypeError:
        return
    emit(
        "WATER.BRANCHES",
        req=["REQ-0009"],
        detail={
            "n_points": n_points,
            "between": result.get("between_branches"),
            "pair_deg": result.get("pair_deg"),
        },
    )


def prove_find_confluences(args, result):
    features = _arg(args, "features", [], 0)
    if features is None:
        return
    features = list(features)
    names = [getattr(f, "name", None) for f in features]
    if not any(isinstance(n, str) and n.startswith("SC_CONF_NEAR") for n in names):
        return

    entries = []
    if isinstance(result, dict):
        for value in result.values():
            if isinstance(value, list):
                entries.extend(value)
    distances = [_num(e.get("dist_m")) for e in entries if isinstance(e, dict)]
    distances = [d for d in distances if d is not None]
    min_dist = min(distances) if distances else None
    has_mountain = bool(entries) and all(
        isinstance(e, dict) and bool(e.get("mountain")) for e in entries
    )
    emit(
        "WATER.CONF.DIRECT",
        req=["REQ-0006"],
        detail={
            "case": "near",
            "total_hits": len(entries),
            "min_dist": min_dist,
            "has_mountain": bool(has_mountain),
        },
    )


def prove_measure_water(args, result):
    if result is None:
        return
    metrics = list(result) if isinstance(result, (list, tuple)) else [result]
    far_names = {"SC_FAR_A", "SC_FAR_B"}
    far = [m for m in metrics if getattr(m, "name", None) in far_names]
    if not far:
        return
    total_conf = 0
    for m in far:
        conf = getattr(m, "confluences", None) or []
        total_conf += len(conf)
    emit(
        "WATER.MEASURE.FAR",
        req=["REQ-0006"],
        detail={
            "far_metric_count": len(far),
            "far_confluence_entries": total_conf,
        },
    )


PROVE = {
    "geosite.water:is_hidden": prove_is_hidden,
    "geosite.water:_crossings_with_circle": prove_crossings_with_circle,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:merge_by_name": prove_merge_by_name,
    "geosite.water:flow_convention_share": prove_flow_convention_share,
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:_detect_loop": prove_detect_loop,
    "geosite.water:site_between_branches": prove_site_between_branches,
    "geosite.water:find_confluences": prove_find_confluences,
    "geosite.water:measure_water": prove_measure_water,
}
>>>
<<<FILE test_scenario.py
from __future__ import annotations

import math

import numpy as np
from pyproj import Transformer

from geosite import geo, water
from geosite.water import Feature

SITE_LAT = 51.5
SITE_LON = -0.1


def _frame():
    epsg = geo.utm_epsg(SITE_LAT, SITE_LON)
    forward = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    inverse = Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
    site_xy = np.array(forward.transform(SITE_LON, SITE_LAT), dtype=float)

    def to_lonlat(dx, dy):
        lon, lat = inverse.transform(site_xy[0] + dx, site_xy[1] + dy)
        return float(lon), float(lat)

    return epsg, site_xy, to_lonlat


def _make(name, coords, *, kind="river", tags=None, osm_id=1):
    return Feature(osm_id, "way", name, kind, tags or {}, coords, False)


def test_scenario_merge_cases():
    contig_a = _make("SC_MERGE_CONTIG", [(-0.1000, 51.5), (-0.0990, 51.5)], osm_id=8101)
    contig_b = _make("SC_MERGE_CONTIG", [(-0.0991, 51.5), (-0.0980, 51.5)], osm_id=8102)
    water.merge_by_name([contig_a, contig_b])

    far_a = _make("SC_MERGE_FAR", [(-0.1000, 51.5), (-0.0990, 51.5)], osm_id=8111)
    far_b = _make("SC_MERGE_FAR", [(-0.0500, 51.5), (-0.0490, 51.5)], osm_id=8112)
    water.merge_by_name([far_a, far_b])

    diff_a = _make("SC_MERGE_DIFF_A", [(-0.1000, 51.5), (-0.0990, 51.5)], osm_id=8121)
    diff_b = _make("SC_MERGE_DIFF_B", [(-0.0991, 51.5), (-0.0980, 51.5)], osm_id=8122)
    water.merge_by_name([diff_a, diff_b])

    anon_a = _make(None, [(-0.1000, 51.5), (-0.0990, 51.5)], osm_id=8801)
    anon_b = _make(None, [(-0.0991, 51.5), (-0.0980, 51.5)], osm_id=8802)
    water.merge_by_name([anon_a, anon_b])

    long_piece = _make(
        "SC_MERGE_START",
        [
            (-0.100, 51.5),
            (-0.099, 51.5),
            (-0.098, 51.5),
            (-0.097, 51.5),
            (-0.096, 51.5),
        ],
        osm_id=8131,
    )
    left_piece = _make(
        "SC_MERGE_START",
        [(-0.101, 51.5), (-0.100, 51.5)],
        osm_id=8132,
    )
    water.merge_by_name([long_piece, left_piece])


def test_scenario_crossing_chord():
    pts = np.array([[-3000.0, -1500.0], [3000.0, -1500.0]], dtype=float)
    water._crossings_with_circle(pts, 2000.0)


def test_scenario_measure_geometry():
    epsg, site_xy, to_lonlat = _frame()

    straight = _make(
        "SC_STRAIGHT",
        [to_lonlat(-1000.0, 500.0), to_lonlat(1000.0, 500.0)],
        osm_id=8201,
    )
    water.measure_feature(
        straight, site_xy=site_xy, lat=SITE_LAT, lon=SITE_LON, epsg=epsg, grid=None
    )

    inner_coords = []
    for theta in np.linspace(-0.35, 0.35, 121):
        inner_coords.append(
            to_lonlat(-500.0 + 600.0 * math.cos(theta), 600.0 * math.sin(theta))
        )
    inner = _make("SC_BEND_INNER", inner_coords, osm_id=8202)
    water.measure_feature(
        inner, site_xy=site_xy, lat=SITE_LAT, lon=SITE_LON, epsg=epsg, grid=None
    )

    outer_coords = []
    for theta in np.linspace(math.pi - 0.35, math.pi + 0.35, 121):
        outer_coords.append(
            to_lonlat(700.0 + 500.0 * math.cos(theta), 500.0 * math.sin(theta))
        )
    outer = _make("SC_BEND_OUTER", outer_coords, osm_id=8203)
    water.measure_feature(
        outer, site_xy=site_xy, lat=SITE_LAT, lon=SITE_LON, epsg=epsg, grid=None
    )

    chord = _make(
        "SC_CHORD",
        [to_lonlat(-3000.0, -1500.0), to_lonlat(3000.0, -1500.0)],
        osm_id=8204,
    )
    water.measure_feature(
        chord, site_xy=site_xy, lat=SITE_LAT, lon=SITE_LON, epsg=epsg, grid=None
    )

    culvert = _make(
        "SC_CULVERT",
        [to_lonlat(-500.0, 0.0), to_lonlat(500.0, 0.0)],
        tags={"tunnel": "culvert"},
        osm_id=8205,
    )
    water.measure_feature(
        culvert, site_xy=site_xy, lat=SITE_LAT, lon=SITE_LON, epsg=epsg, grid=None
    )


class _EastSlopeGrid:
    def point_value(self, x, y):
        return -x / 100.0


def test_scenario_flow_share():
    epsg, _, _ = _frame()
    down = _make(
        "SC_FLOW_DOWN",
        [(-0.110, 51.5), (-0.100, 51.5)],
        osm_id=8301,
    )
    up = _make(
        "SC_FLOW_UP",
        [(-0.100, 51.5), (-0.110, 51.5)],
        osm_id=8302,
    )
    water.flow_convention_share([down, up], _EastSlopeGrid(), epsg)
    water.flow_convention_share([down], None, epsg)


def test_scenario_visibility():
    epsg, site_xy, to_lonlat = _frame()

    class FakeValley:
        def __init__(self, site):
            self.sx = float(site[0])
            self.sy = float(site[1])

        def point_value(self, x, y):
            dx = float(x) - self.sx
            dy = float(y) - self.sy
            if -2000.0 <= dx <= 10000.0 and abs(dy) <= 3500.0:
                return 100.0 + 0.05 * abs(dy)
            return float("nan")

    feature = _make(
        "SC_VIS",
        [to_lonlat(-1000.0, 0.0), to_lonlat(9000.0, 0.0)],
        osm_id=8401,
    )
    water.measure_feature(
        feature,
        site_xy=site_xy,
        lat=SITE_LAT,
        lon=SITE_LON,
        epsg=epsg,
        grid=FakeValley(site_xy),
    )


def test_scenario_confluences():
    epsg, site_xy, to_lonlat = _frame()

    near_a = _make(
        "SC_CONF_NEAR_A",
        [to_lonlat(-500.0, 0.0), to_lonlat(500.0, 0.0)],
        osm_id=8501,
    )
    near_b = _make(
        "SC_CONF_NEAR_B",
        [to_lonlat(0.0, -500.0), to_lonlat(0.0, 500.0)],
        osm_id=8502,
    )
    water.find_confluences(
        [near_a, near_b], site_xy=site_xy, epsg=epsg, radius_m=5000
    )

    far_a_ll = [to_lonlat(4000.0, -1000.0), to_lonlat(6000.0, 1000.0)]
    far_b_ll = [to_lonlat(4000.0, 1000.0), to_lonlat(6000.0, -1000.0)]

    def way(element_id, name, coords):
        return {
            "type": "way",
            "id": element_id,
            "tags": {"waterway": "river", "name": name},
            "geometry": [{"lon": lon, "lat": lat} for lon, lat in coords],
        }

    payload = {
        "elements": [
            way(8601, "SC_FAR_A", far_a_ll),
            way(8602, "SC_FAR_B", far_b_ll),
        ]
    }
    water.measure_water(
        SITE_LAT,
        SITE_LON,
        epsg=epsg,
        grid=None,
        site_xy=site_xy,
        radius_m=8000,
        allow_network=False,
        payload=payload,
    )
>>>
<<<FILE bugs.json
{
  "REQ-0002#C3": "merge_by_name наращивает цепочку только со стороны её хвоста. Кусок, примыкающий к началу уже выбранной цепочки, не присоединяется, и одна река остаётся двумя линиями.",
  "REQ-0004#C1": "_crossings_with_circle отбрасывает отрезок, у которого оба конца вне круга, по условию (da-radius)*(db-radius)>0. Хорда, проходящая через круг, даёт 0 пересечений вместо 2.",
  "REQ-0004#C2": "Из-за пропуска хордового пересечения measure_feature использует концы ломаной вместо точек пересечения с кругом 2 км, поэтому in_mountain и out_mountain не соответствуют азимутам входа и выхода.",
  "REQ-0006#C2": "measure_water ищет слияния только среди линий, у которых есть точка ближе 3 км к участку, хотя radius_m по умолчанию равен 8 км. Слияние примерно в 5 км не попадает в confluences.",
  "REQ-0008#C1": "В measure_feature _line_of_sight вызывается от np.zeros(2) к абсолютным координатам выхода воды, тогда как рельеф и участок заданы в абсолютных координатах site_xy. При site_xy != 0 видимость возвращается как None или считается неверно.",
  "REQ-0010#C1": "README обещает closure_index = 1 - width/4 км, а _water_mouth считает enclosure/(1+enclosure) или возвращает null. Опубликованная в README формула не выполняется."
}
>>>

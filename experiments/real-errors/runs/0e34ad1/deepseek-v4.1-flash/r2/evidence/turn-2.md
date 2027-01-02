<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 26301, "completion_tokens": 16377, "total_tokens": 42678, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 14080, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 4297, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.01170159, "allowance": 0.00702095, "tokens": {"input": 12221, "output": 16377, "reasoning": 4297, "cache_read": 14080, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Кусочки одного именованного водотока из OSM перед измерением склеиваются в линию: подряд идущие куски с разрывом не более 150 м должны принадлежать одной линии независимо от того, к какому концу уже собранной цепочки они примыкают; куски с большим разрывом, разные имена и анонимные куски не склеиваются.",
    "source": "README.md, раздел «Вода» (склейка ways по имени); src/geosite/water.py, merge_by_name и её docstring",
    "claims": [
      {
        "id": "C1",
        "text": "Непрерывная цепочка именованных кусков, у которой куски примыкают к обоим концам самого длинного куска, должна дать одну MergedLine.",
        "expect": [
          {"match": {"event": "WATER.MERGE", "detail.has_named": true}, "min": 1},
          {"none": {"event": "WATER.MERGE", "detail.split_connected": true}}
        ]
      },
      {
        "id": "C2",
        "text": "Куски с разрывом больше допустимого не должны сливаться в одну линию.",
        "expect": [
          {"match": {"event": "WATER.MERGE", "detail.n_input": {"gte": 2}}, "min": 1},
          {"none": {"event": "WATER.MERGE", "detail.overmerged": true}}
        ]
      },
      {
        "id": "C3",
        "text": "Анонимные куски не склеиваются между собой.",
        "expect": [
          {"match": {"event": "WATER.MERGE", "detail.has_anonymous": true}, "min": 1},
          {"none": {"event": "WATER.MERGE", "detail.anonymous_overmerged": true}}
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "Вода с тегами tunnel=culvert, covered=yes/culvert или location=underground распознаётся как скрытая, а измеренная такая вода имеет kind=culvert.",
    "source": "README.md, таблица «Вода» (скрытая вода); src/geosite/water.py, is_hidden и поле WaterMetrics.kind",
    "claims": [
      {
        "id": "C1",
        "text": "Признак скрытой воды определяется именно по перечисленным тегам и не срабатывает на обычной воде.",
        "expect": [
          {"match": {"event": "WATER.HIDDEN", "detail.expected_hidden": true, "detail.recognized": true}, "min": 1},
          {"none": {"event": "WATER.HIDDEN", "detail.expected_hidden": true, "detail.recognized": false}},
          {"none": {"event": "WATER.HIDDEN", "detail.expected_hidden": false, "detail.recognized": true}}
        ]
      },
      {
        "id": "C2",
        "text": "Если входная вода скрыта, результат измерения имеет kind=culvert.",
        "expect": [
          {"match": {"event": "WATER.MEASURE", "detail.hidden_expected": true, "detail.hidden_kind_ok": true}, "min": 1},
          {"none": {"event": "WATER.MEASURE", "detail.hidden_expected": true, "detail.hidden_kind_ok": false}}
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "Для 來水/去水 находились точки входа и выхода русла из круга заданного радиуса: пересечение с окружностью должно обнаруживаться на каждом отрезке ломаной, который реально пересекает окружность.",
    "source": "README.md, таблица «Вода» (來水 / 去水: азимуты входа и выхода из круга 2 км); src/geosite/water.py, _crossings_with_circle",
    "claims": [
      {
        "id": "C1",
        "text": "Отрезок, оба конца которого лежат снаружи окружности, но сам отрезок проходит сквозь неё, даёт две точки пересечения.",
        "expect": [
          {"match": {"event": "WATER.CIRCLE", "detail.radius_m": 2000.0, "detail.expected_count": 2}, "min": 1},
          {"none": {"event": "WATER.CIRCLE", "detail.missing_crossings": true}}
        ]
      },
      {
        "id": "C2",
        "text": "Возвращённые точки пересечения лежат на заданной окружности.",
        "expect": [
          {"match": {"event": "WATER.CIRCLE", "detail.radius_m": {"exists": true}}, "min": 1},
          {"none": {"event": "WATER.CIRCLE", "detail.off_circle": true}}
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "Ближайшее расстояние до русла измеряется до ломаной в метрах; сторона участка относительно центра кривизны даёт inner/outer вместе с радиусом кривизны, а прямой участок у участка распознаётся как прямой.",
    "source": "README.md, таблица «Вода» (ближайшее расстояние, обнимает/отворачивается, прямой участок); поля WaterMetrics nearest_m, bend, curvature_radius_m, straight_at_site",
    "claims": [
      {
        "id": "C1",
        "text": "Поле nearest_m совпадает с независимо посчитанным расстоянием от участка до сегментов русла.",
        "expect": [
          {"match": {"event": "WATER.MEASURE", "detail.nearest_expected_m": {"exists": true}}, "min": 1},
          {"none": {"event": "WATER.MEASURE", "detail.nearest_mismatch": true}}
        ]
      },
      {
        "id": "C2",
        "text": "Прямое русло даёт straight_at_site=true; дуга вокруг участка — bend=inner, дуга с центром по другую сторону от участка — bend=outer, с ненулевым радиусом.",
        "expect": [
          {"match": {"event": "WATER.MEASURE", "detail.feature_name": "PROBE_STRAIGHT", "detail.straight_at_site": true}, "min": 1},
          {"match": {"event": "WATER.MEASURE", "detail.feature_name": "PROBE_INNER", "detail.bend": "inner", "detail.curvature_radius_m": {"gt": 500}}, "min": 1},
          {"match": {"event": "WATER.MEASURE", "detail.feature_name": "PROBE_OUTER", "detail.bend": "outer", "detail.curvature_radius_m": {"gt": 500}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "Слияния разных водотоков находятся как пересечения их линий; каждая запись слияния содержит расстояние до участка и гору (азимут) без отсутствующих полей и без расстояний за пределами заданного радиуса.",
    "source": "README.md, таблица «Вода» (слияния); src/geosite/water.py, find_confluences",
    "claims": [
      {
        "id": "C1",
        "text": "На перекрещивающихся водотоках слияние найдено, а записи о слияниях корректны.",
        "expect": [
          {"match": {"event": "WATER.CONFLUENCE", "detail.reported": {"gt": 0}}, "min": 1},
          {"none": {"event": "WATER.CONFLUENCE", "detail.bad_entry": true}}
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "Излучина распознаётся, если две части русла разнесены по длине не менее чем на 1.5 км и сближаются меньше порога; для найденной петли сообщается, лежит ли участок внутри неё.",
    "source": "README.md, таблица «Вода» (излучина); src/geosite/water.py, _detect_loop",
    "claims": [
      {
        "id": "C1",
        "text": "Петля U-образной формы распознаётся, а прямая линия не распознаётся как петля.",
        "expect": [
          {"match": {"event": "WATER.LOOP", "detail.expected_detected": true, "detail.detected": true}, "min": 1},
          {"match": {"event": "WATER.LOOP", "detail.detected": false}, "min": 1},
          {"none": {"event": "WATER.LOOP", "detail.mismatch": true}}
        ]
      },
      {
        "id": "C2",
        "text": "Если участок находится внутри обнаруженной петли, site_inside=true.",
        "expect": [
          {"match": {"event": "WATER.LOOP", "detail.site_inside": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0007": {
    "text": "Признак between_branches истинен, когда около участка есть две ветви русла примерно с противоположных направлений, и ложен для одной односторонней ветви.",
    "source": "src/geosite/water.py, site_between_branches и поле between_branches; README.md, описание излучины и ветвей русла",
    "claims": [
      {
        "id": "C1",
        "text": "Две ветви по разные стороны участка дают between_branches=true.",
        "expect": [
          {"match": {"event": "WATER.BETWEEN", "detail.between_branches": true}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Одна ветвь с одной стороны участка даёт between_branches=false.",
        "expect": [
          {"match": {"event": "WATER.BETWEEN", "detail.between_branches": false}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0008": {
    "text": "Водные врата измеряют долину в точке выхода воды из круга 8 км: ширина берётся поперёк локального течения в точке выхода, сообщаются высоты бортов, а closure_index считается по ширине как 1 − ширина / 4 км.",
    "source": "README.md, таблица «Вода» (водные врата); src/geosite/water.py, _water_mouth и поле water_mouth",
    "claims": [
      {
        "id": "C1",
        "text": "На изогнутом русле ширина долины измеряется поперёк локального направления русла в точке выхода, а не поперёк вектора от ближайшей к участку точки до выхода.",
        "expect": [
          {"match": {"event": "WATER.MEASURE", "detail.mouth_width_expected_m": {"gt": 0}}, "min": 1},
          {"none": {"event": "WATER.MEASURE", "detail.mouth_width_mismatch": true}}
        ]
      },
      {
        "id": "C2",
        "text": "Запись водных врат содержит ширину, высоты бортов и closure_index.",
        "expect": [
          {"match": {"event": "WATER.MEASURE", "detail.has_mouth": true, "detail.banks_present": true, "detail.mouth_width_m": {"gt": 0}, "detail.mouth_closure_index": {"exists": true}}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "Для ширины не больше 4 км closure_index равен 1 − ширина / 4000 м.",
        "expect": [
          {"match": {"event": "WATER.MEASURE", "detail.closure_checked": true}, "min": 1},
          {"none": {"event": "WATER.MEASURE", "detail.closure_mismatch": true}}
        ]
      }
    ]
  },
  "REQ-0009": {
    "text": "Видимость ухода воды определяется прямой видимостью по рельефу из точки участка с высотой глаза 2 м до точки выхода воды.",
    "source": "README.md, таблица «Вода» (видимость ухода воды); src/geosite/water.py, _line_of_sight и outflow_visible",
    "claims": [
      {
        "id": "C1",
        "text": "Если между участком и точкой выхода есть высокий барьер, outflow_visible=false; луч должен начинаться из участка, а не из начала координат.",
        "expect": [
          {"match": {"event": "WATER.MEASURE", "detail.visibility_checked": true}, "min": 1},
          {"none": {"event": "WATER.MEASURE", "detail.visibility_mismatch": true}}
        ]
      }
    ]
  },
  "REQ-0010": {
    "text": "Доля кусков реки, где порядок отрисовки OSM совпадает с падением рельефа, считается по концам кусков: конец ниже начала не менее чем на заданный перепад считается совпавшим.",
    "source": "README.md, таблица «Вода» (соглашение OSM ↔ рельеф); src/geosite/water.py, flow_convention_share",
    "claims": [
      {
        "id": "C1",
        "text": "На двух одинаковых по геометрии, но противоположно ориентированных кусках с одним согласным рельефу получается доля 0.5.",
        "expect": [
          {"match": {"event": "WATER.FLOW_SHARE", "detail.total": {"gt": 0}}, "min": 1},
          {"none": {"event": "WATER.FLOW_SHARE", "detail.mismatch": true}}
        ]
      }
    ]
  },
  "REQ-0011": {
    "text": "Пока HydroRIVERS не подключён, поле order не заполняется; доля воды по секторам (water_share) не выдаётся.",
    "source": "README.md, раздел «Чего пока нет и почему»; поля WaterMetrics.order и отсутствие water_share",
    "claims": [
      {
        "id": "C1",
        "text": "В измеренной воде order отсутствует (None).",
        "expect": [
          {"match": {"event": "WATER.MEASURE", "detail.order_present": false}, "min": 1},
          {"none": {"event": "WATER.MEASURE", "detail.order_present": true}}
        ]
      },
      {
        "id": "C2",
        "text": "В результате измерения нет поля water_share.",
        "expect": [
          {"match": {"event": "WATER.MEASURE", "detail.has_water_share": false}, "min": 1},
          {"none": {"event": "WATER.MEASURE", "detail.has_water_share": true}}
        ]
      }
    ]
  }
}
>>>
<<<FILE provers.py
import math

import numpy as np
from probe import emit

_MISSING = object()


def _arg(args, name, idx=None, default=_MISSING):
    if isinstance(args, dict):
        if name in args:
            return args[name]
        kw = args.get("kwargs")
        if isinstance(kw, dict) and name in kw:
            return kw[name]
        if idx is not None:
            for k in (idx, str(idx), f"arg{idx}", f"pos{idx}"):
                if k in args:
                    return args[k]
            pos = args.get("args")
            if isinstance(pos, (list, tuple)) and idx < len(pos):
                return pos[idx]
    elif isinstance(args, (list, tuple)) and idx is not None and idx < len(args):
        return args[idx]
    return default


def _attr(obj, name, default=None):
    if isinstance(obj, dict):
        return obj.get(name, default)
    return getattr(obj, name, default)


def _haversine(a, b):
    lon1, lat1 = float(a[0]), float(a[1])
    lon2, lat2 = float(b[0]), float(b[1])
    r = 6371008.8
    p1 = math.radians(lat1)
    p2 = math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    h = math.sin(dp / 2.0) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2.0) ** 2
    return 2.0 * r * math.asin(min(1.0, math.sqrt(h)))


def _transform_coords(coords, epsg):
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    xs, ys = tr.transform([c[0] for c in coords], [c[1] for c in coords])
    return np.column_stack([xs, ys])


def _min_segment_distance(pts, point):
    pts = np.asarray(pts, dtype=float)
    p = np.asarray(point, dtype=float)
    if len(pts) == 1:
        return float(np.hypot(*(pts[0] - p)))
    best = float("inf")
    for a, b in zip(pts[:-1], pts[1:]):
        ab = b - a
        denom = float(np.dot(ab, ab))
        if denom <= 1e-18:
            q = a
        else:
            t = float(np.dot(p - a, ab) / denom)
            t = max(0.0, min(1.0, t))
            q = a + ab * t
        best = min(best, float(np.hypot(*(q - p))))
    return best


def _dedupe_points(points, tol=0.05):
    out = []
    for p in points:
        arr = np.asarray(p, dtype=float)
        if not any(float(np.hypot(*(arr - q))) <= tol for q in out):
            out.append(arr)
    return out


def _circle_intersections(pts, radius):
    pts = np.asarray(pts, dtype=float)
    out = []
    r2 = float(radius) ** 2
    if len(pts) < 2:
        return out
    for a, b in zip(pts[:-1], pts[1:]):
        d = b - a
        aa = float(np.dot(d, d))
        if aa <= 1e-18:
            continue
        bb = 2.0 * float(np.dot(a, d))
        cc = float(np.dot(a, a)) - r2
        disc = bb * bb - 4.0 * aa * cc
        if disc < -1e-7:
            continue
        disc = max(0.0, disc)
        root = math.sqrt(disc)
        if root <= 1e-9:
            ts = [-bb / (2.0 * aa)]
        else:
            ts = [(-bb - root) / (2.0 * aa), (-bb + root) / (2.0 * aa)]
        for t in ts:
            if -1e-7 <= t <= 1.0 + 1e-7:
                tc = max(0.0, min(1.0, t))
                out.append(a + d * tc)
    return _dedupe_points(out)


def _polyline_cum(pts):
    diffs = np.diff(pts, axis=0)
    seg = np.hypot(diffs[:, 0], diffs[:, 1])
    return np.concatenate([[0.0], np.cumsum(seg)])


def _expected_los(grid, start, end, eye_m=2.0, step_m=50.0):
    dx = float(end[0] - start[0])
    dy = float(end[1] - start[1])
    length = math.hypot(dx, dy)
    if length < 1.0:
        return True
    z0 = float(grid.point_value(float(start[0]), float(start[1])))
    z1 = float(grid.point_value(float(end[0]), float(end[1])))
    if math.isnan(z0) or math.isnan(z1):
        return None
    h0 = z0 + eye_m
    h1 = z1 + 0.5
    n = max(2, int(length / step_m))
    for k in range(1, n):
        t = k / n
        z = float(grid.point_value(float(start[0] + dx * t), float(start[1] + dy * t)))
        if math.isnan(z):
            continue
        if z > h0 + (h1 - h0) * t + 1.0:
            return False
    return True


def _expected_mouth_width(grid, feature, site_xy, epsg, flow_chosen):
    coords = _attr(feature, "coords", None)
    if not coords or len(coords) < 2 or site_xy is None or epsg is None:
        return None
    abs_pts = _transform_coords(coords, epsg)
    rel = abs_pts - np.asarray(site_xy, dtype=float)
    crosses = _circle_intersections(rel, 8000.0)
    if not crosses:
        return None
    if flow_chosen == "downstream_toward_start":
        exit_rel = crosses[0]
    else:
        exit_rel = crosses[-1]

    best_idx = None
    best_dist = float("inf")
    for idx, (a, b) in enumerate(zip(rel[:-1], rel[1:])):
        ab = b - a
        denom = float(np.dot(ab, ab))
        if denom <= 1e-18:
            q = a
        else:
            t = float(np.dot(exit_rel - a, ab) / denom)
            t = max(0.0, min(1.0, t))
            q = a + ab * t
        d = float(np.hypot(*(exit_rel - q)))
        if d < best_dist:
            best_dist = d
            best_idx = idx
    if best_idx is None:
        return None

    a = rel[best_idx]
    b = rel[best_idx + 1]
    tangent = b - a
    norm = float(np.hypot(*tangent))
    if norm < 1e-9:
        return None
    tangent = tangent / norm
    if flow_chosen == "downstream_toward_start":
        tangent = -tangent
    perp = np.array([-tangent[1], tangent[0]], dtype=float)

    exit_abs = exit_rel + np.asarray(site_xy, dtype=float)
    z0 = float(grid.point_value(float(exit_abs[0]), float(exit_abs[1])))
    if math.isnan(z0):
        return None

    widths = []
    for sign in (1.0, -1.0):
        width = 0.0
        for step in range(1, 61):
            d = step * 50.0
            p = exit_abs + perp * sign * d
            z = float(grid.point_value(float(p[0]), float(p[1])))
            if math.isnan(z):
                break
            width = d
            if z - z0 > 20.0:
                break
        widths.append(width)
    return float(widths[0] + widths[1])


def prove_is_hidden(args, result):
    tags = _arg(args, "tags", 0, None)
    if not isinstance(tags, dict):
        expected = None
    else:
        expected = (
            (tags.get("tunnel") or "").lower() == "culvert"
            or (tags.get("covered") or "").lower() in {"yes", "culvert"}
            or (tags.get("location") or "").lower() == "underground"
        )
    emit(
        "WATER.HIDDEN",
        req=["REQ-0002"],
        detail={
            "expected_hidden": expected,
            "recognized": bool(result),
        },
    )


def _is_anonymous_line(m):
    name = _attr(m, "name", None)
    if name is None:
        return True
    s = str(name)
    return s == "" or s.startswith("#")


def prove_merge_by_name(args, result):
    features = _arg(args, "features", 0, None)
    if features is None:
        return
    max_gap_raw = _arg(args, "max_gap_m", None, 150.0)
    max_gap = 150.0 if max_gap_raw is None else float(max_gap_raw)

    relevant_kinds = {"river", "stream", "canal", "lake", "sea", "dock"}
    relevant = []
    for f in features:
        kind = _attr(f, "kind", None)
        if kind in relevant_kinds:
            relevant.append(f)

    named_groups = {}
    anonymous_count = 0
    has_named = False
    has_anonymous = False

    for f in relevant:
        fname = _attr(f, "name", None)
        fkind = _attr(f, "kind", "")
        if fname:
            has_named = True
            named_groups.setdefault((fname, fkind), []).append(f)
        else:
            has_anonymous = True
            anonymous_count += 1

    expected_total = anonymous_count

    for items in named_groups.values():
        n = len(items)
        parent = list(range(n))

        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        def union(a, b):
            ra, rb = find(a), find(b)
            if ra != rb:
                parent[rb] = ra

        endpoints = []
        for f in items:
            coords = _attr(f, "coords", []) or []
            if coords:
                endpoints.append((coords[0], coords[-1]))
            else:
                endpoints.append((None, None))

        for i in range(n):
            for j in range(i + 1, n):
                ei = endpoints[i]
                ej = endpoints[j]
                close = False
                for pi in ei:
                    if pi is None:
                        continue
                    for pj in ej:
                        if pj is None:
                            continue
                        if _haversine(pi, pj) <= max_gap:
                            close = True
                            break
                    if close:
                        break
                if close:
                    union(i, j)

        roots = {find(i) for i in range(n)}
        expected_total += len(roots)

    result_list = list(result) if result is not None else []
    actual_total = len(result_list)
    actual_anonymous = sum(1 for m in result_list if _is_anonymous_line(m))

    emit(
        "WATER.MERGE",
        req=["REQ-0001"],
        detail={
            "n_input": len(features),
            "has_named": bool(has_named),
            "has_anonymous": bool(has_anonymous),
            "expected_lines": int(expected_total),
            "actual_lines": int(actual_total),
            "split_connected": bool(actual_total > expected_total),
            "overmerged": bool(actual_total < expected_total),
            "anonymous_expected": int(anonymous_count),
            "anonymous_actual": int(actual_anonymous),
            "anonymous_overmerged": bool(anonymous_count > actual_anonymous),
        },
    )


def prove_circle_crossings(args, result):
    pts = _arg(args, "pts", 0, None)
    radius = _arg(args, "radius", 1, None)
    if pts is None or radius is None:
        return
    pts_arr = np.asarray(pts, dtype=float)
    radius = float(radius)
    expected = _circle_intersections(pts_arr, radius)
    actual_raw = list(result) if result is not None else []
    actual = _dedupe_points(actual_raw, tol=0.05)

    off_circle = False
    for p in actual:
        if abs(float(np.hypot(*p)) - radius) > 0.5:
            off_circle = True
            break

    emit(
        "WATER.CIRCLE",
        req=["REQ-0003"],
        detail={
            "radius_m": radius,
            "expected_count": int(len(expected)),
            "actual_count": int(len(actual)),
            "missing_crossings": bool(len(actual) < len(expected)),
            "off_circle": bool(off_circle),
        },
    )


def prove_measure_feature(args, result):
    if result is None:
        return
    feature = _arg(args, "feature", 0, None)
    site_xy = _arg(args, "site_xy", 1, None)
    epsg = _arg(args, "epsg", 4, None)
    grid = _arg(args, "grid", 5, None)

    tags = _attr(feature, "tags", {}) or {}
    if isinstance(tags, dict):
        hidden_expected = (
            (tags.get("tunnel") or "").lower() == "culvert"
            or (tags.get("covered") or "").lower() in {"yes", "culvert"}
            or (tags.get("location") or "").lower() == "underground"
        )
    else:
        hidden_expected = False

    hidden_kind_ok = None
    if hidden_expected:
        hidden_kind_ok = bool(_attr(result, "kind", None) == "culvert")

    nearest_expected = None
    nearest_mismatch = None
    coords = _attr(feature, "coords", None)
    if coords and site_xy is not None and epsg is not None:
        try:
            abs_pts = _transform_coords(coords, epsg)
            rel = abs_pts - np.asarray(site_xy, dtype=float)
            nearest_expected = _min_segment_distance(rel, np.zeros(2))
            actual_nearest = _attr(result, "nearest_m", None)
            if actual_nearest is not None:
                nearest_mismatch = bool(abs(float(actual_nearest) - nearest_expected) > 2.0)
        except Exception:
            nearest_expected = None

    mouth = _attr(result, "water_mouth", None)
    has_mouth = mouth is not None
    mouth_width = _attr(mouth, "width_m", None) if mouth is not None else None
    mouth_closure = _attr(mouth, "closure_index", None) if mouth is not None else None
    banks_present = False
    if mouth is not None:
        banks_present = (
            _attr(mouth, "left_hill_m", None) is not None
            and _attr(mouth, "right_hill_m", None) is not None
        )

    closure_checked = False
    closure_mismatch = None
    if mouth_width is not None and float(mouth_width) <= 4000.0 and mouth_closure is not None:
        closure_checked = True
        expected_closure = 1.0 - float(mouth_width) / 4000.0
        closure_mismatch = bool(abs(float(mouth_closure) - expected_closure) > 0.02)

    role = _attr(grid, "probe_role", None) if grid is not None else None

    visibility_checked = False
    visibility_mismatch = None
    if role == "visibility_wall" and site_xy is not None:
        try:
            exit_xy = np.asarray(_attr(grid, "probe_exit_xy", None), dtype=float)
            expected_visible = _expected_los(grid, np.asarray(site_xy, dtype=float), exit_xy)
            actual_visible = _attr(result, "outflow_visible", None)
            visibility_checked = True
            if expected_visible is not None and actual_visible is not None:
                visibility_mismatch = bool(bool(actual_visible) != bool(expected_visible))
        except Exception:
            visibility_checked = False

    mouth_width_expected = None
    mouth_width_mismatch = None
    if role == "mouth_orientation" and site_xy is not None and epsg is not None:
        try:
            expected_width = _expected_mouth_width(
                grid, feature, site_xy, epsg, _attr(result, "flow_chosen", None)
            )
            if expected_width is not None and mouth_width is not None:
                mouth_width_expected = expected_width
                mouth_width_mismatch = bool(abs(float(mouth_width) - expected_width) > 50.0)
        except Exception:
            mouth_width_expected = None

    emit(
        "WATER.MEASURE",
        req=["REQ-0002", "REQ-0004", "REQ-0008", "REQ-0009", "REQ-0011"],
        detail={
            "feature_name": _attr(feature, "name", None),
            "kind": _attr(result, "kind", None),
            "hidden_expected": bool(hidden_expected),
            "hidden_kind_ok": hidden_kind_ok,
            "nearest_m": _attr(result, "nearest_m", None),
            "nearest_expected_m": nearest_expected,
            "nearest_mismatch": nearest_mismatch,
            "bend": _attr(result, "bend", None),
            "curvature_radius_m": _attr(result, "curvature_radius_m", None),
            "straight_at_site": _attr(result, "straight_at_site", None),
            "has_mouth": bool(has_mouth),
            "banks_present": bool(banks_present),
            "mouth_width_m": mouth_width,
            "mouth_closure_index": mouth_closure,
            "closure_checked": bool(closure_checked),
            "closure_mismatch": closure_mismatch,
            "outflow_visible": _attr(result, "outflow_visible", None),
            "visibility_checked": bool(visibility_checked),
            "visibility_mismatch": visibility_mismatch,
            "mouth_width_expected_m": mouth_width_expected,
            "mouth_width_mismatch": mouth_width_mismatch,
            "order_present": bool(_attr(result, "order", None) is not None),
            "has_water_share": bool(hasattr(result, "water_share")),
        },
    )


def prove_find_confluences(args, result):
    if not isinstance(result, dict):
        return
    reported = 0
    bad_entry = False
    radius_raw = _arg(args, "radius_m", None, 8000.0)
    radius = 8000.0 if radius_raw is None else float(radius_raw)

    for entries in result.values():
        if not isinstance(entries, list):
            bad_entry = True
            continue
        for entry in entries:
            reported += 1
            if not isinstance(entry, dict):
                bad_entry = True
                continue
            if "with" not in entry or "dist_m" not in entry or "mountain" not in entry:
                bad_entry = True
                continue
            try:
                dist = float(entry["dist_m"])
                if dist < 0.0 or dist > radius + 0.01:
                    bad_entry = True
            except Exception:
                bad_entry = True

    emit(
        "WATER.CONFLUENCE",
        req=["REQ-0005"],
        detail={
            "reported": int(reported),
            "bad_entry": bool(bad_entry),
        },
    )


def prove_detect_loop(args, result):
    pts = _arg(args, "pts", 0, None)
    if pts is None:
        return
    pts_arr = np.asarray(pts, dtype=float)
    near_raw = _arg(args, "near_m", None, 1400.0)
    apart_raw = _arg(args, "apart_m", None, 1500.0)
    near_m = 1400.0 if near_raw is None else float(near_raw)
    apart_m = 1500.0 if apart_raw is None else float(apart_raw)

    expected_detected = False
    expected_gap = None
    if len(pts_arr) >= 2:
        cum = _polyline_cum(pts_arr)
        stride = max(1, len(pts_arr) // 500)
        for i in range(0, len(pts_arr), stride):
            for j in range(i + 2, len(pts_arr), stride):
                along = float(cum[j] - cum[i])
                if along < apart_m:
                    continue
                gap = float(np.hypot(*(pts_arr[i] - pts_arr[j])))
                if gap <= near_m and (expected_gap is None or gap < expected_gap):
                    expected_gap = gap
                    expected_detected = True

    detected = result is not None
    actual_gap = None
    site_inside = None
    if isinstance(result, dict):
        actual_gap = result.get("gap_m")
        site_inside = result.get("site_inside")

    emit(
        "WATER.LOOP",
        req=["REQ-0006"],
        detail={
            "expected_detected": bool(expected_detected),
            "detected": bool(detected),
            "expected_gap_m": expected_gap,
            "gap_m": actual_gap,
            "site_inside": site_inside,
            "mismatch": bool(expected_detected != detected),
        },
    )


def prove_site_between_branches(args, result):
    pts = _arg(args, "pts", 0, None)
    n_points = len(pts) if pts is not None else 0
    between = bool(result.get("between_branches")) if isinstance(result, dict) else False
    emit(
        "WATER.BETWEEN",
        req=["REQ-0007"],
        detail={
            "n_points": int(n_points),
            "between_branches": between,
        },
    )


def prove_flow_convention_share(args, result):
    features = _arg(args, "features", 0, None)
    grid = _arg(args, "grid", 1, None)
    epsg = _arg(args, "epsg", 2, None)
    min_drop_raw = _arg(args, "min_drop_m", None, 1.0)
    min_drop = 1.0 if min_drop_raw is None else float(min_drop_raw)

    total = 0
    agree = 0
    expected = None

    if features is not None and grid is not None and epsg is not None:
        try:
            for f in features:
                kind = _attr(f, "kind", None)
                coords = _attr(f, "coords", None)
                if kind not in {"river", "stream"} or not coords or len(coords) < 2:
                    continue
                abs_pts = _transform_coords([coords[0], coords[-1]], epsg)
                z0 = float(grid.point_value(float(abs_pts[0][0]), float(abs_pts[0][1])))
                z1 = float(grid.point_value(float(abs_pts[1][0]), float(abs_pts[1][1])))
                if math.isnan(z0) or math.isnan(z1):
                    continue
                total += 1
                if z1 < z0 - min_drop:
                    agree += 1
            if total > 0:
                expected = round(agree / total, 2)
        except Exception:
            expected = None

    actual = result if result is not None else None
    mismatch = None
    if expected is not None and actual is not None:
        mismatch = bool(abs(float(actual) - float(expected)) > 0.011)

    emit(
        "WATER.FLOW_SHARE",
        req=["REQ-0010"],
        detail={
            "total": int(total),
            "agree": int(agree),
            "expected": expected,
            "actual": actual,
            "mismatch": mismatch,
        },
    )


PROVE = {
    "geosite.water:is_hidden": prove_is_hidden,
    "geosite.water:merge_by_name": prove_merge_by_name,
    "geosite.water:_crossings_with_circle": prove_circle_crossings,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:find_confluences": prove_find_confluences,
    "geosite.water:_detect_loop": prove_detect_loop,
    "geosite.water:site_between_branches": prove_site_between_branches,
    "geosite.water:flow_convention_share": prove_flow_convention_share,
}
>>>
<<<FILE test_scenario.py
import math

import numpy as np
from pyproj import Transformer

from geosite import water
from geosite.water import Feature

SITE_LAT = 51.5
SITE_LON = -0.1
EPSG = 32630

_FORWARD = Transformer.from_crs("EPSG:4326", f"EPSG:{EPSG}", always_xy=True)
_INVERSE = Transformer.from_crs(f"EPSG:{EPSG}", "EPSG:4326", always_xy=True)
_SITE_XY = np.array(_FORWARD.transform(SITE_LON, SITE_LAT), dtype=float)


def _coords_from_rel(rel_points):
    rel = np.asarray(rel_points, dtype=float)
    xs = _SITE_XY[0] + rel[:, 0]
    ys = _SITE_XY[1] + rel[:, 1]
    lons, lats = _INVERSE.transform(xs, ys)
    return list(zip(lons, lats))


def _feature(name, rel_points=None, coords=None, kind="river", tags=None, osm_id=1):
    if coords is None:
        coords = _coords_from_rel(rel_points)
    return Feature(osm_id, "way", name, kind, tags or {}, coords, False)


def test_merge_chain_with_pieces_on_both_ends():
    lon0 = -0.10
    lat0 = 51.5
    middle = Feature(
        11, "way", "PROBE_CHAIN", "river", {},
        [(lon0 + i * 0.001, lat0) for i in range(11)], False
    )
    upstream = Feature(
        12, "way", "PROBE_CHAIN", "river", {},
        [(lon0 - 0.001, lat0), (lon0, lat0)], False
    )
    downstream = Feature(
        13, "way", "PROBE_CHAIN", "river", {},
        [(lon0 + 0.010, lat0), (lon0 + 0.011, lat0)], False
    )
    water.merge_by_name(features=[middle, upstream, downstream])


def test_merge_anonymous_contiguous_pieces():
    lon0 = -0.10
    lat0 = 51.5
    a = Feature(
        21, "way", None, "river", {},
        [(lon0, lat0), (lon0 + 0.001, lat0)], False
    )
    b = Feature(
        22, "way", None, "river", {},
        [(lon0 + 0.001, lat0), (lon0 + 0.002, lat0)], False
    )
    water.merge_by_name(features=[a, b])


def test_sparse_segment_crosses_circle():
    pts = np.array([[-3000.0, 1000.0], [3000.0, 1000.0]], dtype=float)
    water._crossings_with_circle(pts=pts, radius=2000.0)


def test_hidden_feature_measurement():
    f = _feature(
        "PROBE_CULVERT",
        rel_points=[[-500.0, 0.0], [-100.0, 0.0]],
        tags={"tunnel": "culvert"},
        osm_id=31,
    )
    water.measure_feature(
        feature=f,
        site_xy=_SITE_XY,
        lat=SITE_LAT,
        lon=SITE_LON,
        epsg=EPSG,
        grid=None,
    )


def test_bend_and_straight_features():
    straight = _feature(
        "PROBE_STRAIGHT",
        rel_points=[[-3000.0, 0.0], [0.0, 0.0], [3000.0, 0.0]],
        tags={"direction": "forward"},
        osm_id=41,
    )
    water.measure_feature(
        feature=straight,
        site_xy=_SITE_XY,
        lat=SITE_LAT,
        lon=SITE_LON,
        epsg=EPSG,
        grid=None,
    )

    inner = _feature(
        "PROBE_INNER",
        rel_points=[[866.025, -500.0], [1000.0, 0.0], [866.025, 500.0]],
        tags={"direction": "forward"},
        osm_id=42,
    )
    water.measure_feature(
        feature=inner,
        site_xy=_SITE_XY,
        lat=SITE_LAT,
        lon=SITE_LON,
        epsg=EPSG,
        grid=None,
    )

    outer = _feature(
        "PROBE_OUTER",
        rel_points=[[4133.975, 500.0], [4000.0, 0.0], [4133.975, -500.0]],
        tags={"direction": "forward"},
        osm_id=43,
    )
    water.measure_feature(
        feature=outer,
        site_xy=_SITE_XY,
        lat=SITE_LAT,
        lon=SITE_LON,
        epsg=EPSG,
        grid=None,
    )


def test_loop_containing_site():
    left = [[-500.0, y] for y in range(-1000, 1001, 100)]
    top = [[x, 1000.0] for x in range(-400, 501, 100)]
    right = [[500.0, y] for y in range(900, -1001, -100)]
    pts = np.array(left + top + right, dtype=float)
    water._detect_loop(pts=pts)


class _VisibilityWallGrid:
    probe_role = "visibility_wall"

    def __init__(self, site_xy, exit_xy):
        self.site_xy = np.asarray(site_xy, dtype=float)
        self.probe_exit_xy = np.asarray(exit_xy, dtype=float)

    def point_value(self, x, y):
        sx, sy = self.site_xy
        ex, ey = self.probe_exit_xy
        if abs(x - (sx + 2000.0)) <= 300.0 and abs(y - sy) <= 500.0:
            return 500.0
        if abs(x - ex) < 10.0 and 500.0 <= abs(y - sy) < 1500.0:
            return 500.0
        return 0.0


def test_outflow_visibility_and_straight_mouth():
    exit_xy = _SITE_XY + np.array([8000.0, 0.0], dtype=float)
    grid = _VisibilityWallGrid(_SITE_XY, exit_xy)
    f = _feature(
        "PROBE_VISIBILITY",
        rel_points=[[-3000.0, 0.0], [10000.0, 0.0]],
        tags={"direction": "forward"},
        osm_id=51,
    )
    water.measure_feature(
        feature=f,
        site_xy=_SITE_XY,
        lat=SITE_LAT,
        lon=SITE_LON,
        epsg=EPSG,
        grid=grid,
    )


class _MouthOrientationGrid:
    probe_role = "mouth_orientation"

    def __init__(self, exit_xy):
        self.exit_xy = np.asarray(exit_xy, dtype=float)
        self.probe_exit_xy = self.exit_xy

    def point_value(self, x, y):
        ex, ey = self.exit_xy
        dx = x - ex
        dy = y - ey
        if abs(dy) < 200.0 and 150.0 <= abs(dx) < 2000.0:
            return 500.0
        return 0.0


def test_mouth_width_uses_local_flow_direction():
    rel = [[0.0, 1000.0], [100.0, 1000.0], [7600.0, 1000.0], [7600.0, 2600.0]]
    exit_y = math.sqrt(8000.0 ** 2 - 7600.0 ** 2)
    exit_xy = _SITE_XY + np.array([7600.0, exit_y], dtype=float)
    grid = _MouthOrientationGrid(exit_xy)
    f = _feature(
        "PROBE_MOUTH_ORIENTATION",
        rel_points=rel,
        tags={"direction": "forward"},
        osm_id=61,
    )
    water.measure_feature(
        feature=f,
        site_xy=_SITE_XY,
        lat=SITE_LAT,
        lon=SITE_LON,
        epsg=EPSG,
        grid=grid,
    )


class _LinearXGrid:
    def __init__(self, site_xy):
        self.site_xy = np.asarray(site_xy, dtype=float)

    def point_value(self, x, y):
        return -(float(x) - float(self.site_xy[0])) / 100.0


def test_flow_convention_share_two_opposite_orientations():
    grid = _LinearXGrid(_SITE_XY)
    forward = _feature(
        "FLOW_FORWARD",
        rel_points=[[0.0, 0.0], [1000.0, 0.0]],
        osm_id=71,
    )
    backward = _feature(
        "FLOW_BACKWARD",
        rel_points=[[1000.0, 0.0], [0.0, 0.0]],
        osm_id=72,
    )
    water.flow_convention_share(
        features=[forward, backward],
        grid=grid,
        epsg=EPSG,
        min_drop_m=1.0,
    )
>>>
<<<FILE bugs.json
{
  "REQ-0001#C1": "merge_by_name наращивает собранную цепочку только с хвоста. Если самый длинный кусок лежит посередине, а другие куски примыкают к обоим его концам, после присоединения одного конца второй оказывается рядом с началом цепочки и не пришивается, хотя разрывы не превышают max_gap_m; непрерывная цепочка разбивается на несколько MergedLine.",
  "REQ-0003#C1": "_crossings_with_circle пропускает отрезок, если оба его конца находятся вне окружности, даже когда сам отрезок проходит сквозь неё: условие (da - radius) * (db - radius) > 0 отбрасывает такой сегмент. В результате теряются точки входа/выхода русла из круга.",
  "REQ-0008#C1": "В measure_feature в _water_mouth как направление течения передаётся вектор от ближайшей к участку точки русла до точки выхода из 8-км круга, а не локальная касательная русла в точке выхода. Поэтому перпендикуляр, по которому измеряется ширина долины, не является поперечником течения в точке выхода.",
  "REQ-0009#C1": "Видимость ухода воды считается лучом из абсолютного начала координат (0, 0), а не из site_xy: measure_feature вызывает _line_of_sight(grid, np.zeros(2), [x_abs, y_abs]). Поэтому outflow_visible определяется по трассе от (0, 0) в UTM, а не от участка."
}
>>>

<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 27888, "completion_tokens": 15481, "total_tokens": 43369, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 14080, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 1846, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.02280408, "allowance": 0.01368245, "tokens": {"input": 13808, "output": 15481, "reasoning": 1846, "cache_read": 14080, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Вода, помеченная как culvert/covered/underground, должна распознаваться как скрытая и в измеренном результате получать kind=culvert; обычная поверхностная вода скрытой не считается.",
    "source": "README.md, раздел «Вода», строка «Скрытая вода»; water.py: is_hidden",
    "claims": [
      {
        "id": "C1",
        "text": "Результат проверки скрытости совпадает с тегами: tunnel=culvert, covered=yes/culvert или location=underground дают True, обычная вода — False.",
        "expect": [
          {"match": {"event": "WATER.HIDDEN", "detail.agrees": {"eq": true}}, "min": 1},
          {"none": {"event": "WATER.HIDDEN", "detail.agrees": {"eq": false}}}
        ]
      },
      {
        "id": "C2",
        "text": "Измеренная скрытая вода имеет kind=culvert.",
        "expect": [
          {"match": {"event": "WATER.FEATURE", "detail.name": {"eq": "ProbeHidden"}, "detail.hidden_kind_ok": {"eq": true}}, "min": 1},
          {"none": {"event": "WATER.FEATURE", "detail.hidden_kind_ok": {"eq": false}}}
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "Куски одной именованной реки сначала склеиваются по имени; близкие концы соединяются, далёкие и анонимные куски не соединяются, разные названия не смешиваются. Поле ways должно считать способы, вошедшие в каждую линию.",
    "source": "README.md, раздел «Вода»; water.py: merge_by_name; смысл поля MergedLine.ways",
    "claims": [
      {
        "id": "C1",
        "text": "Число линий после склейки соответствует числу связных групп кусков для каждого именованного водотока; анонимные куски остаются раздельными.",
        "expect": [
          {"match": {"event": "WATER.MERGE", "detail.component_count_ok": {"eq": true}}, "min": 1},
          {"none": {"event": "WATER.MERGE", "detail.component_count_ok": {"eq": false}}}
        ]
      },
      {
        "id": "C2",
        "text": "Сумма ways по линиям одной группы равна числу исходных кусков этой группы.",
        "expect": [
          {"match": {"event": "WATER.MERGE", "detail.ways_sum_ok": {"eq": true}}, "min": 1},
          {"none": {"event": "WATER.MERGE", "detail.ways_sum_ok": {"eq": false}}}
        ]
      },
      {
        "id": "C3",
        "text": "measure_water сначала склеивает куски одной реки и выдаёт одну запись измерения для этой реки.",
        "expect": [
          {"match": {"event": "WATER.ITEM", "detail.name": {"eq": "ProbeSplitRiver"}, "detail.duplicate_name": {"eq": false}}, "min": 1},
          {"none": {"event": "WATER.ITEM", "detail.name": {"eq": "ProbeSplitRiver"}, "detail.duplicate_name": {"eq": true}}}
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "Ближайшее расстояние до воды измеряется до ломаной русла в метрах.",
    "source": "README.md, таблица «Что считается по каждой воде», строка «Ближайшее расстояние»",
    "claims": [
      {
        "id": "C1",
        "text": "nearest_m совпадает с независимо посчитанным расстоянием от участка до ближайшего отрезка ломаной с точностью до округления 0.1 м.",
        "expect": [
          {"match": {"event": "WATER.FEATURE", "detail.nearest_ok": {"eq": true}}, "min": 1},
          {"none": {"event": "WATER.FEATURE", "detail.nearest_ok": {"eq": false}}}
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "Вход и выход воды из круга 2 км определяются пересечениями русла с окружностью и переводятся в горы; направление определяется выбранным течением.",
    "source": "README.md, таблица воды, строка «來水 / 去水»; water.py: _crossings_with_circle",
    "claims": [
      {
        "id": "C1",
        "text": "Функция пересечения ломаной с окружностью возвращает все точки пересечения, включая случай, когда оба конца отрезка снаружи, а сам отрезок пересекает круг.",
        "expect": [
          {"match": {"event": "WATER.CROSSING", "detail.chord_case": {"eq": true}}, "min": 1},
          {"none": {"event": "WATER.CROSSING", "detail.chord_ok": {"eq": false}}}
        ]
      },
      {
        "id": "C2",
        "text": "in_mountain и out_mountain совпадают с горами первых и последних пересечений русла с кругом 2 км с учётом направления течения.",
        "expect": [
          {"match": {"event": "WATER.FEATURE", "detail.az_ok": {"eq": true}}, "min": 1},
          {"none": {"event": "WATER.FEATURE", "detail.az_ok": {"eq": false}}}
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "Измеряются радиус кривизны и сторона участка относительно центра кривизны: inner внутри изгиба, outer снаружи; модуль не выносит оценок вида «нефритовый пояс» или «обратный лук».",
    "source": "README.md, таблица воды, строка «Обнимает или отворачивается»; water.py, docstring модуля",
    "claims": [
      {
        "id": "C1",
        "text": "Радиус кривизны и метка inner/outer совпадают с независимо построенной окружностью через соседние вершины у ближайшего участка.",
        "expect": [
          {"match": {"event": "WATER.FEATURE", "detail.name": {"eq": "ProbeBendInner"}, "detail.bend_calc_ok": {"eq": true}}, "min": 1},
          {"none": {"event": "WATER.FEATURE", "detail.bend_calc_ok": {"eq": false}}}
        ]
      },
      {
        "id": "C2",
        "text": "Поле bend принимает только допустимые измерительные значения inner/outer/None и не содержит оценочных ярлыков.",
        "expect": [
          {"match": {"event": "WATER.FEATURE", "detail.bend_allowed": {"eq": true}}, "min": 1},
          {"none": {"event": "WATER.FEATURE", "detail.bend_allowed": {"eq": false}}}
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "Прямой участок у участка определяется радиусом кривизны больше 5 км (или отсутствием кривизны для прямой).",
    "source": "README.md, таблица воды, строка «Прямой участок у участка»; WaterMetrics.straight_at_site",
    "claims": [
      {
        "id": "C1",
        "text": "При расстоянии до воды менее 2 км straight_at_site истинно тогда и только тогда, когда радиус отсутствует или больше 5000 м.",
        "expect": [
          {"match": {"event": "WATER.FEATURE", "detail.straight_ok": {"eq": true}}, "min": 1},
          {"none": {"event": "WATER.FEATURE", "detail.straight_ok": {"eq": false}}}
        ]
      }
    ]
  },
  "REQ-0007": {
    "text": "Слияния — это пересечения разных водотоков; для каждого указываются расстояние от участка и гора, а в measure_water слияния прикрепляются к обоим измеренным водотокам.",
    "source": "README.md, таблица воды, строка «Слияния»; water.py: find_confluences",
    "claims": [
      {
        "id": "C1",
        "text": "find_confluences находит пересечение двух разных водотоков, возвращает запись для обоих и указывает корректные расстояние и гору; записи симметричны.",
        "expect": [
          {"match": {"event": "WATER.CONFLUENCE", "detail.probe_conf_ok": {"eq": true}}, "min": 1},
          {"none": {"event": "WATER.CONFLUENCE", "detail.probe_conf_ok": {"eq": false}}},
          {"none": {"event": "WATER.CONFLUENCE", "detail.sym_ok": {"eq": false}}}
        ]
      },
      {
        "id": "C2",
        "text": "После measure_water слияние присутствует в измерениях обоих участвующих водотоков.",
        "expect": [
          {"match": {"event": "WATER.ITEM", "detail.name": {"eq": "ProbeConfA"}, "detail.has_confluence": {"eq": true}}, "min": 1},
          {"match": {"event": "WATER.ITEM", "detail.name": {"eq": "ProbeConfB"}, "detail.has_confluence": {"eq": true}}, "min": 1},
          {"none": {"event": "WATER.ITEM", "detail.name": {"eq": "ProbeConfA"}, "detail.has_confluence": {"eq": false}}},
          {"none": {"event": "WATER.ITEM", "detail.name": {"eq": "ProbeConfB"}, "detail.has_confluence": {"eq": false}}}
        ]
      }
    ]
  },
  "REQ-0008": {
    "text": "Водные врата измеряются там, где вода уходит из круга 8 км: ширина долины поперёк течения, высоты бортов и closure_index = 1 − ширина/4 км.",
    "source": "README.md, таблица воды, строки «Водные врата» и описание closure_index; water.py: _water_mouth",
    "claims": [
      {
        "id": "C1",
        "text": "При выходе воды из круга измеряются неотрицательная ширина долины и неотрицательные высоты бортов; water_mouth присутствует в результате.",
        "expect": [
          {"match": {"event": "WATER.FEATURE", "detail.name": {"eq": "ProbeGate"}, "detail.mouth_present": {"eq": true}}, "min": 1},
          {"match": {"event": "WATER.MOUTH", "detail.width_nonneg": {"eq": true}}, "min": 1},
          {"match": {"event": "WATER.MOUTH", "detail.hills_nonneg": {"eq": true}}, "min": 1},
          {"none": {"event": "WATER.MOUTH", "detail.width_nonneg": {"eq": false}}},
          {"none": {"event": "WATER.MOUTH", "detail.hills_nonneg": {"eq": false}}}
        ]
      },
      {
        "id": "C2",
        "text": "closure_index равен 1 − width_m / 4000 с точностью до округления.",
        "expect": [
          {"match": {"event": "WATER.MOUTH"}, "min": 1},
          {"none": {"event": "WATER.MOUTH", "detail.closure_formula_ok": {"eq": false}}}
        ]
      }
    ]
  },
  "REQ-0009": {
    "text": "Видимость ухода воды — прямая видимость по рельефу из самого участка с высотой глаза 2 м.",
    "source": "README.md, таблица воды, строка «Видимость ухода воды»; water.py: _line_of_sight",
    "claims": [
      {
        "id": "C1",
        "text": "При наличии валидного плоского рельефа и вычисленных водных врат outflow_visible должно быть булевым и на плоской местности истинным, а не отсутствовать из-за неверной точки старта.",
        "expect": [
          {"match": {"event": "WATER.FEATURE", "detail.name": {"eq": "ProbeGate"}, "detail.visibility_case": {"eq": true}}, "min": 1},
          {"none": {"event": "WATER.FEATURE", "detail.name": {"eq": "ProbeGate"}, "detail.bad_visibility": {"eq": true}}}
        ]
      }
    ]
  },
  "REQ-0010": {
    "text": "Излучина определяется минимальным разрывом между двумя частями русла, разнесёнными по длине не менее чем на 1.5 км; указывается, лежит ли участок внутри петли.",
    "source": "README.md, таблица воды, строка «Излучина»; water.py: _detect_loop",
    "claims": [
      {
        "id": "C1",
        "text": "На U-образном русле вокруг участка возвращается петля с along_m не менее 1500 м, положительным разрывом, согласованным ratio и site_inside=True.",
        "expect": [
          {"match": {"event": "WATER.LOOP", "detail.site_inside": {"eq": true}}, "min": 1},
          {"none": {"event": "WATER.LOOP", "detail.loop_rules_ok": {"eq": false}}}
        ]
      }
    ]
  },
  "REQ-0011": {
    "text": "Соглашение OSM ↔ рельеф — доля кусков реки, где порядок отрисовки OSM идёт вниз по рельефу хотя бы на заданный перепад.",
    "source": "README.md, таблица воды, строка «Соглашение OSM ↔ рельеф»; water.py: flow_convention_share",
    "claims": [
      {
        "id": "C1",
        "text": "Доля совпавших кусков совпадает с независимым подсчётом по концам кусков и высотам рельефа.",
        "expect": [
          {"match": {"event": "WATER.FLOW_SHARE", "detail.share_ok": {"eq": true}}, "min": 1},
          {"none": {"event": "WATER.FLOW_SHARE", "detail.share_ok": {"eq": false}}}
        ]
      }
    ]
  },
  "REQ-0012": {
    "text": "Поле flow_agree означает согласие направления, полученного по рельефу, с направлением OSM для этого водотока; flow_dem_dir соответствует знаку наклона рельефа.",
    "source": "Смысл полей WaterMetrics flow_dem_dir, flow_osm_dir, flow_agree, dem_slope_m_per_km",
    "claims": [
      {
        "id": "C1",
        "text": "Если flow_dem_dir и flow_osm_dir присутствуют, flow_agree истинно тогда и только тогда, когда они равны.",
        "expect": [
          {"match": {"event": "WATER.ITEM", "detail.name": {"eq": "ProbeFlowTarget"}}, "min": 1},
          {"none": {"event": "WATER.ITEM", "detail.name": {"eq": "ProbeFlowTarget"}, "detail.bad_flow_agree": {"eq": true}}}
        ]
      },
      {
        "id": "C2",
        "text": "При отрицательном наклоне рельефа flow_dem_dir направлен к концу линии, при положительном — к началу.",
        "expect": [
          {"match": {"event": "WATER.FEATURE", "detail.name": {"eq": "ProbeFlowTarget"}, "detail.dem_flow_sign_ok": {"eq": true}}, "min": 1},
          {"none": {"event": "WATER.FEATURE", "detail.dem_flow_sign_ok": {"eq": false}}}
        ]
      }
    ]
  },
  "REQ-0013": {
    "text": "HydroRIVERS не подключён, поэтому у крупных рек поле order отсутствует (None), пакет не притворяется, что порядок реки определён.",
    "source": "README.md, раздел «Чего пока нет и почему»; WaterMetrics.order",
    "claims": [
      {
        "id": "C1",
        "text": "В измеренных результатах order не заполнен.",
        "expect": [
          {"match": {"event": "WATER.FEATURE", "detail.order_present": {"eq": false}}, "min": 1},
          {"none": {"event": "WATER.FEATURE", "detail.order_present": {"eq": true}}}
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
from pyproj import Transformer

from probe import emit


def _arg(args, name, default=None):
    if isinstance(args, dict):
        return args.get(name, default)
    return default


def _feature_name(obj):
    return getattr(obj, "name", None)


def _feature_coords(obj):
    return list(getattr(obj, "coords", []) or [])


def _rel_coords(obj, site_xy, epsg):
    coords = _feature_coords(obj)
    if len(coords) < 1:
        return np.zeros((0, 2), dtype=float)
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{int(epsg)}", always_xy=True)
    lons = [float(c[0]) for c in coords]
    lats = [float(c[1]) for c in coords]
    xs, ys = tr.transform(lons, lats)
    arr = np.column_stack([np.asarray(xs, dtype=float), np.asarray(ys, dtype=float)])
    return arr - np.asarray(site_xy, dtype=float)


def _abs_coords(obj, epsg):
    coords = _feature_coords(obj)
    if not coords:
        return np.zeros((0, 2), dtype=float)
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{int(epsg)}", always_xy=True)
    lons = [float(c[0]) for c in coords]
    lats = [float(c[1]) for c in coords]
    xs, ys = tr.transform(lons, lats)
    return np.column_stack([np.asarray(xs, dtype=float), np.asarray(ys, dtype=float)])


def _min_dist_to_origin(pts):
    pts = np.asarray(pts, dtype=float)
    if len(pts) == 1:
        return float(np.hypot(pts[0, 0], pts[0, 1])), 0
    best = float("inf")
    best_idx = 0
    p = np.zeros(2, dtype=float)
    for i in range(len(pts) - 1):
        a = pts[i]
        b = pts[i + 1]
        ab = b - a
        den = float(np.dot(ab, ab))
        if den <= 1e-18:
            proj = a
        else:
            t = float(np.dot(p - a, ab) / den)
            t = max(0.0, min(1.0, t))
            proj = a + ab * t
        d = float(np.hypot(proj[0], proj[1]))
        if d < best:
            best = d
            best_idx = i
    return best, best_idx


def _circle_hits(pts, radius):
    pts = np.asarray(pts, dtype=float)
    radius = float(radius)
    out = []
    for i in range(max(0, len(pts) - 1)):
        a = pts[i]
        b = pts[i + 1]
        d = b - a
        A = float(np.dot(d, d))
        if A <= 1e-18:
            continue
        B = float(2.0 * np.dot(a, d))
        C = float(np.dot(a, a) - radius * radius)
        disc = B * B - 4.0 * A * C
        if disc < -1e-6:
            continue
        if disc < 0.0:
            disc = 0.0
        root = math.sqrt(disc)
        roots = [(-B - root) / (2.0 * A)]
        if root > 1e-9:
            roots.append((-B + root) / (2.0 * A))
        for t in roots:
            if -1e-9 <= t <= 1.0 + 1e-9:
                tt = max(0.0, min(1.0, float(t)))
                out.append(a + d * tt)
    return out


def _segment_intersections(a, b):
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    out = []
    for i in range(max(0, len(a) - 1)):
        p = a[i]
        q = a[i + 1]
        rv = q - p
        for j in range(max(0, len(b) - 1)):
            r = b[j]
            s = b[j + 1]
            sv = s - r
            den = float(rv[0] * sv[1] - rv[1] * sv[0])
            if abs(den) < 1e-12:
                continue
            qp = r - p
            t = float((qp[0] * sv[1] - qp[1] * sv[0]) / den)
            u = float((qp[0] * rv[1] - qp[1] * rv[0]) / den)
            if 0.0 <= t <= 1.0 and 0.0 <= u <= 1.0:
                out.append(p + rv * t)
    return out


def _circumcenter_ind(a, b, c):
    ax, ay = float(a[0]), float(a[1])
    bx, by = float(b[0]), float(b[1])
    cx, cy = float(c[0]), float(c[1])
    d = 2.0 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
    if abs(d) < 1e-12:
        return None
    a2 = ax * ax + ay * ay
    b2 = bx * bx + by * by
    c2 = cx * cx + cy * cy
    ux = (a2 * (by - cy) + b2 * (cy - ay) + c2 * (ay - by)) / d
    uy = (a2 * (cx - bx) + b2 * (ax - cx) + c2 * (bx - ax)) / d
    return np.array([ux, uy], dtype=float)


def _mountain_of(point):
    from geosite import geo

    x, y = float(point[0]), float(point[1])
    bearing = math.degrees(math.atan2(x, y)) % 360.0
    return geo.mountain_name(bearing)


def _geo_distance_m(a, b):
    # a and b are (lon, lat)
    lon1, lat1 = float(a[0]), float(a[1])
    lon2, lat2 = float(b[0]), float(b[1])
    r = 6371008.8
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlam = math.radians(lon2 - lon1)
    h = math.sin(dphi / 2.0) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlam / 2.0) ** 2
    return 2.0 * r * math.asin(min(1.0, math.sqrt(h)))


def _expected_hidden(tags):
    tags = tags or {}
    if (str(tags.get("tunnel") or "").lower() == "culvert"):
        return True
    if (str(tags.get("covered") or "").lower() in {"yes", "culvert"}):
        return True
    if (str(tags.get("location") or "").lower() == "underground"):
        return True
    return False


def prove_is_hidden(args, result):
    try:
        tags = _arg(args, "tags", {}) or {}
        expected = _expected_hidden(tags)
        actual = bool(result)
        emit(
            "WATER.HIDDEN",
            req=["REQ-0001"],
            detail={
                "expected": bool(expected),
                "actual": bool(actual),
                "agrees": bool(actual == expected),
            },
        )
    except Exception:
        return


def _piece_touches(f1, f2, max_gap):
    c1 = _feature_coords(f1)
    c2 = _feature_coords(f2)
    if not c1 or not c2:
        return False
    ends1 = [c1[0], c1[-1]]
    ends2 = [c2[0], c2[-1]]
    best = float("inf")
    for p in ends1:
        for q in ends2:
            d = _geo_distance_m(p, q)
            if d < best:
                best = d
    return best <= float(max_gap)


def prove_merge_by_name(args, result):
    try:
        features = list(_arg(args, "features", []) or [])
        if not features:
            return
        names = [str(_feature_name(f)) for f in features if _feature_name(f) is not None]
        if not any(n.startswith("Probe") for n in names):
            return

        max_gap = float(_arg(args, "max_gap_m", 150.0))
        lines = list(result or [])

        groups = {}
        anonymous = []
        for f in features:
            name = _feature_name(f)
            kind = str(getattr(f, "kind", ""))
            if name is not None and str(name).startswith("Probe"):
                groups.setdefault((str(name), kind), []).append(f)
            elif name is None:
                anonymous.append(f)

        for (name, kind), items in groups.items():
            n = len(items)
            parent = list(range(n))

            def find(x):
                while parent[x] != x:
                    parent[x] = parent[parent[x]]
                    x = parent[x]
                return x

            def union(x, y):
                rx, ry = find(x), find(y)
                if rx != ry:
                    parent[ry] = rx

            for i in range(n):
                for j in range(i + 1, n):
                    if _piece_touches(items[i], items[j], max_gap):
                        union(i, j)
            expected_count = len({find(i) for i in range(n)})
            matched = [
                ln for ln in lines
                if _feature_name(ln) == name and str(getattr(ln, "kind", "")) == kind
            ]
            ways_sum = sum(int(getattr(ln, "ways", 0) or 0) for ln in matched)
            emit(
                "WATER.MERGE",
                req=["REQ-0002"],
                detail={
                    "group": name,
                    "anonymous": False,
                    "input": int(n),
                    "actual_lines": int(len(matched)),
                    "expected_lines": int(expected_count),
                    "component_count_ok": bool(len(matched) == expected_count),
                    "ways_sum": int(ways_sum),
                    "ways_sum_ok": bool(ways_sum == n),
                },
            )

        if anonymous:
            by_kind = {}
            for f in anonymous:
                by_kind.setdefault(str(getattr(f, "kind", "")), []).append(f)

            def is_anonymous_line(ln):
                nm = _feature_name(ln)
                return nm is None or str(nm).startswith("#")

            for kind, items in by_kind.items():
                # Анонимные куски не склеиваются: каждый исходный кусок должен остаться
                # отдельной линией. В ключе группы анонимный кусок получает синтетическое
                # имя "#<osm_id>", поэтому отдельную линию ищем и по такому имени.
                expected_count = len(items)
                matched = [
                    ln for ln in lines
                    if is_anonymous_line(ln) and str(getattr(ln, "kind", "")) == kind
                ]
                ways_sum = sum(int(getattr(ln, "ways", 0) or 0) for ln in matched)
                emit(
                    "WATER.MERGE",
                    req=["REQ-0002"],
                    detail={
                        "group": "__anonymous__",
                        "anonymous": True,
                        "input": int(len(items)),
                        "actual_lines": int(len(matched)),
                        "expected_lines": int(expected_count),
                        "component_count_ok": bool(len(matched) == expected_count),
                        "ways_sum": int(ways_sum),
                        "ways_sum_ok": bool(ways_sum == len(items)),
                    },
                )
    except Exception:
        return


def prove_crossings_with_circle(args, result):
    try:
        pts = np.asarray(_arg(args, "pts"), dtype=float)
        radius = float(_arg(args, "radius"))
        if len(pts) != 2 or radius <= 0.0:
            return
        d0 = float(np.hypot(pts[0, 0], pts[0, 1]))
        d1 = float(np.hypot(pts[1, 0], pts[1, 1]))
        if not (d0 > radius * (1.0 + 1e-12) and d1 > radius * (1.0 + 1e-12)):
            return
        expected = _circle_hits(pts, radius)
        if len(expected) < 2:
            return
        actual = list(result or [])
        ok = len(actual) == len(expected)
        if ok:
            for k in range(len(expected)):
                a = np.asarray(actual[k], dtype=float)
                e = np.asarray(expected[k], dtype=float)
                if float(np.hypot(a[0] - e[0], a[1] - e[1])) > 1.0:
                    ok = False
                    break
        emit(
            "WATER.CROSSING",
            req=["REQ-0004"],
            detail={
                "chord_case": True,
                "chord_ok": bool(ok),
                "expected_count": int(len(expected)),
                "actual_count": int(len(actual)),
            },
        )
    except Exception:
        return


def prove_measure_feature(args, result):
    try:
        feature = _arg(args, "feature")
        name = _feature_name(feature)
        if name is None or not str(name).startswith("Probe"):
            return

        site_xy = np.asarray(_arg(args, "site_xy"), dtype=float)
        epsg = int(_arg(args, "epsg"))
        pts = _rel_coords(feature, site_xy, epsg)
        detail = {"name": str(name)}

        if result is None:
            detail["discarded"] = True
            emit("WATER.FEATURE", req=["REQ-0003"], detail=detail)
            return

        if len(pts) >= 2:
            nearest_ind, seg_idx = _min_dist_to_origin(pts)
            nearest_res = float(getattr(result, "nearest_m", float("nan")))
            detail["nearest_ok"] = bool(abs(nearest_res - nearest_ind) <= 0.2)
        else:
            seg_idx = 0

        bend = getattr(result, "bend", None)
        detail["bend_allowed"] = bool(bend in {None, "inner", "outer"})
        detail["order_present"] = bool(getattr(result, "order", None) is not None)

        # Горы входа/выхода по независимо найденным пересечениям круга 2 км.
        if len(pts) >= 2:
            r_in = float(_arg(args, "in_radius_m", 2000.0))
            hits = _circle_hits(pts, r_in)
            if len(hits) >= 2:
                a, b = hits[0], hits[-1]
            else:
                a, b = pts[0], pts[-1]
            if getattr(result, "flow_chosen", None) == "downstream_toward_start":
                a, b = b, a
            exp_in = _mountain_of(a)
            exp_out = _mountain_of(b)
            detail["az_ok"] = bool(
                getattr(result, "in_mountain", None) == exp_in
                and getattr(result, "out_mountain", None) == exp_out
            )

        # Кривизна на дуге окружности.
        if str(name).startswith("ProbeBend") and len(pts) >= 3:
            i = min(max(int(seg_idx), 1), len(pts) - 2)
            center = _circumcenter_ind(pts[i - 1], pts[i], pts[i + 1])
            if center is not None:
                rad = float(np.hypot(center[0] - pts[i, 0], center[1] - pts[i, 1]))
                rad_res = getattr(result, "curvature_radius_m", None)
                rad_ok = rad_res is not None and abs(float(rad_res) - rad) <= 1.0
                to_center = center - pts[i]
                to_site = -pts[i]
                if float(np.hypot(to_site[0], to_site[1])) > 1.0 and float(np.hypot(to_center[0], to_center[1])) > 1.0:
                    expected_bend = "inner" if float(np.dot(to_center, to_site)) > 0.0 else "outer"
                    bend_ok = (bend == expected_bend)
                else:
                    bend_ok = False
                detail["bend_calc_ok"] = bool(rad_ok and bend_ok)
            else:
                detail["bend_calc_ok"] = False

        # Прямой участок у участка.
        nearest_val = getattr(result, "nearest_m", None)
        if nearest_val is not None and float(nearest_val) < 2000.0:
            rr = getattr(result, "curvature_radius_m", None)
            expected_straight = (rr is None) or (float(rr) > 5000.0)
            detail["straight_ok"] = bool(bool(getattr(result, "straight_at_site", False)) == expected_straight)

        # Скрытая вода.
        tags = getattr(feature, "tags", {}) or {}
        expected_hidden = bool(getattr(feature, "hidden", False)) or _expected_hidden(tags)
        if expected_hidden:
            detail["hidden_kind_ok"] = bool(getattr(result, "kind", None) == "culvert")

        mouth = getattr(result, "water_mouth", None)
        detail["mouth_present"] = bool(mouth is not None)

        # Видимость ухода воды: проверяем только на заведомо валидном плоском рельефе.
        grid = _arg(args, "grid")
        if str(name) == "ProbeGate" and grid is not None and mouth is not None and len(pts) >= 2:
            r_meso = float(_arg(args, "meso_radius_m", 8000.0))
            outer = _circle_hits(pts, r_meso)
            if outer:
                if getattr(result, "flow_chosen", None) == "downstream_toward_start":
                    exit_pt = outer[0]
                else:
                    exit_pt = outer[-1]
                start_abs = site_xy.copy()
                end_abs = site_xy + exit_pt
                vals = []
                for t in np.linspace(0.0, 1.0, 41):
                    p = start_abs + (end_abs - start_abs) * float(t)
                    vals.append(float(grid.point_value(float(p[0]), float(p[1]))))
                if all(math.isfinite(z) and abs(z) < 0.05 for z in vals):
                    detail["visibility_case"] = True
                    detail["bad_visibility"] = bool(getattr(result, "outflow_visible", None) is not True)

        # Направление по DEM должно соответствовать знаку наклона.
        slope = getattr(result, "dem_slope_m_per_km", None)
        fdir = getattr(result, "flow_dem_dir", None)
        if slope is not None and fdir is not None:
            expected_dir = "downstream_toward_end" if float(slope) < 0.0 else "downstream_toward_start"
            detail["dem_flow_sign_ok"] = bool(fdir == expected_dir)

        emit("WATER.FEATURE", req=["REQ-0003", "REQ-0004", "REQ-0005", "REQ-0006"], detail=detail)
    except Exception:
        return


def prove_water_mouth(args, result):
    try:
        if not isinstance(result, dict):
            return
        width = float(result.get("width_m", 0.0))
        closure = float(result.get("closure_index", 0.0))
        left_hill = float(result.get("left_hill_m", 0.0))
        right_hill = float(result.get("right_hill_m", 0.0))
        expected_closure = 1.0 - width / 4000.0
        emit(
            "WATER.MOUTH",
            req=["REQ-0008"],
            detail={
                "width_m": width,
                "closure_index": closure,
                "width_nonneg": bool(width >= 0.0),
                "hills_nonneg": bool(left_hill >= 0.0 and right_hill >= 0.0),
                "closure_formula_ok": bool(abs(closure - expected_closure) <= 0.015),
            },
        )
    except Exception:
        return


def prove_detect_loop(args, result):
    try:
        if result is None or not isinstance(result, dict):
            return
        gap = float(result.get("gap_m", 0.0))
        along = float(result.get("along_m", 0.0))
        ratio = float(result.get("ratio", 0.0))
        apart = float(_arg(args, "apart_m", 1500.0))
        ratio_expected = along / max(gap, 1.0)
        rules_ok = (
            along >= apart - 0.11
            and gap >= 0.0
            and abs(ratio - ratio_expected) <= 0.02
        )
        emit(
            "WATER.LOOP",
            req=["REQ-0010"],
            detail={
                "gap_m": gap,
                "along_m": along,
                "ratio": ratio,
                "site_inside": bool(result.get("site_inside", False)),
                "loop_rules_ok": bool(rules_ok),
            },
        )
    except Exception:
        return


def prove_flow_convention_share(args, result):
    try:
        features = list(_arg(args, "features", []) or [])
        if not any(
            _feature_name(f) is not None and str(_feature_name(f)).startswith("ProbeShare")
            for f in features
        ):
            return
        grid = _arg(args, "grid")
        epsg = int(_arg(args, "epsg"))
        min_drop = float(_arg(args, "min_drop_m", 1.0))
        if grid is None:
            return

        tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
        agree = 0
        total = 0
        for f in features:
            if str(getattr(f, "kind", "")) not in {"river", "stream"}:
                continue
            coords = _feature_coords(f)
            if len(coords) < 2:
                continue
            first = coords[0]
            last = coords[-1]
            xs, ys = tr.transform([float(first[0]), float(last[0])], [float(first[1]), float(last[1])])
            z0 = float(grid.point_value(float(xs[0]), float(ys[0])))
            z1 = float(grid.point_value(float(xs[1]), float(ys[1])))
            if not (math.isfinite(z0) and math.isfinite(z1)):
                continue
            total += 1
            if z1 < z0 - min_drop:
                agree += 1

        expected = None if total == 0 else round(agree / total, 2)
        ok = (result is None and expected is None) or (
            result is not None and expected is not None and abs(float(result) - expected) <= 1e-9
        )
        emit(
            "WATER.FLOW_SHARE",
            req=["REQ-0011"],
            detail={
                "expected": expected,
                "actual": result,
                "share_ok": bool(ok),
            },
        )
    except Exception:
        return


def prove_find_confluences(args, result):
    try:
        features = list(_arg(args, "features", []) or [])
        names = [str(_feature_name(f)) for f in features if _feature_name(f) is not None]
        if not any(n.startswith("ProbeConf") for n in names):
            return

        res = result if isinstance(result, dict) else {}
        sym_ok = True
        actual_entries = []
        for key, entries in res.items():
            for entry in entries or []:
                actual_entries.append((float(entry.get("dist_m", 0.0)), entry.get("mountain")))
                other = entry.get("with")
                reciprocal = False
                for back in res.get(other, []) or []:
                    if (
                        back.get("with") == key
                        and abs(float(back.get("dist_m", 0.0)) - float(entry.get("dist_m", 0.0))) <= 0.2
                        and back.get("mountain") == entry.get("mountain")
                    ):
                        reciprocal = True
                        break
                if not reciprocal:
                    sym_ok = False

        probe_ok = None
        probe_feats = [
            f for f in features
            if _feature_name(f) is not None and str(_feature_name(f)).startswith("ProbeConf")
        ]
        if len(probe_feats) == 2:
            site_xy = np.asarray(_arg(args, "site_xy"), dtype=float)
            epsg = int(_arg(args, "epsg"))
            radius = float(_arg(args, "radius_m", 8000.0))
            a = _rel_coords(probe_feats[0], site_xy, epsg)
            b = _rel_coords(probe_feats[1], site_xy, epsg)
            hits = [h for h in _segment_intersections(a, b) if float(np.hypot(h[0], h[1])) <= radius]
            expected_entries = []
            for h in hits:
                d = round(float(np.hypot(h[0], h[1])), 1)
                m = _mountain_of(h)
                expected_entries.append((d, m))
                expected_entries.append((d, m))
            expected_entries.sort(key=lambda x: (x[0], str(x[1])))
            actual_sorted = sorted(actual_entries, key=lambda x: (x[0], str(x[1])))
            probe_ok = len(actual_sorted) == len(expected_entries)
            if probe_ok:
                for (ad, am), (ed, em) in zip(actual_sorted, expected_entries):
                    if abs(ad - ed) > 0.2 or am != em:
                        probe_ok = False
                        break

        emit(
            "WATER.CONFLUENCE",
            req=["REQ-0007"],
            detail={
                "sym_ok": bool(sym_ok),
                "probe_conf_ok": None if probe_ok is None else bool(probe_ok),
                "entries": int(len(actual_entries)),
            },
        )
    except Exception:
        return


def prove_measure_water(args, result):
    try:
        items = list(result or [])
        probe_items = [
            m for m in items
            if _feature_name(m) is not None and str(_feature_name(m)).startswith("Probe")
        ]
        if not probe_items:
            return

        counts = {}
        for m in probe_items:
            nm = str(_feature_name(m))
            counts[nm] = counts.get(nm, 0) + 1

        for m in probe_items:
            nm = str(_feature_name(m))
            fdem = getattr(m, "flow_dem_dir", None)
            fosm = getattr(m, "flow_osm_dir", None)
            bad_flow_agree = None
            if fdem is not None and fosm is not None:
                expected = (fdem == fosm)
                bad_flow_agree = bool(getattr(m, "flow_agree", None) != expected)
            confs = list(getattr(m, "confluences", []) or [])
            emit(
                "WATER.ITEM",
                req=["REQ-0002", "REQ-0007", "REQ-0012"],
                detail={
                    "name": nm,
                    "kind": getattr(m, "kind", None),
                    "duplicate_name": bool(counts.get(nm, 0) > 1),
                    "has_confluence": bool(len(confs) > 0),
                    "confluence_count": int(len(confs)),
                    "bad_flow_agree": bad_flow_agree,
                },
            )
    except Exception:
        return


PROVE = {
    "geosite.water:is_hidden": prove_is_hidden,
    "geosite.water:merge_by_name": prove_merge_by_name,
    "geosite.water:_crossings_with_circle": prove_crossings_with_circle,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:_detect_loop": prove_detect_loop,
    "geosite.water:flow_convention_share": prove_flow_convention_share,
    "geosite.water:find_confluences": prove_find_confluences,
    "geosite.water:measure_water": prove_measure_water,
}
>>>
<<<FILE test_scenario.py
from __future__ import annotations

import numpy as np
from pyproj import Transformer

from geosite import water
from geosite.water import Feature


_LAT = 51.5
_LON = -0.1
_EPSG = 32630

_FWD = Transformer.from_crs("EPSG:4326", f"EPSG:{_EPSG}", always_xy=True)
_INV = Transformer.from_crs(f"EPSG:{_EPSG}", "EPSG:4326", always_xy=True)
_SITE_X, _SITE_Y = _FWD.transform(_LON, _LAT)
_SITE = np.array([_SITE_X, _SITE_Y], dtype=float)

_NEXT_ID = 10000


def _lonlat_from_offsets(offsets):
    xs = [_SITE_X + float(dx) for dx, _ in offsets]
    ys = [_SITE_Y + float(dy) for _, dy in offsets]
    lons, lats = _INV.transform(xs, ys)
    return [(float(lon), float(lat)) for lon, lat in zip(lons, lats)]


def _feature(name, offsets, kind="river", tags=None, osm_id=None):
    global _NEXT_ID
    if osm_id is None:
        _NEXT_ID += 1
        osm_id = _NEXT_ID
    return Feature(
        int(osm_id),
        "way",
        name,
        kind,
        dict(tags or {}),
        _lonlat_from_offsets(offsets),
        False,
    )


class _PlaneGrid:
    """Синтетическая UTM-сетка: валидна только рядом с участком, z = slope * dx."""

    def __init__(self, slope=0.0, radius=25000.0):
        self.slope = float(slope)
        self.radius = float(radius)

    def point_value(self, x, y):
        if abs(float(x) - _SITE_X) > self.radius or abs(float(y) - _SITE_Y) > self.radius:
            return float("nan")
        return self.slope * (float(x) - _SITE_X)


def _way_element(osm_id, name, offsets, tags=None):
    base = {"waterway": "river"}
    if name is not None:
        base["name"] = name
    if tags:
        base.update(tags)
    coords = _lonlat_from_offsets(offsets)
    return {
        "type": "way",
        "id": int(osm_id),
        "tags": base,
        "geometry": [{"lon": lon, "lat": lat} for lon, lat in coords],
    }


def test_probe_merge_by_name():
    features = [
        _feature("ProbeMerged", [(0, 0), (100, 0)]),
        _feature("ProbeMerged", [(120, 0), (220, 0)]),
        _feature("ProbeDistant", [(0, 5000), (100, 5000)]),
        _feature("ProbeDistant", [(2000, 5000), (2100, 5000)]),
        _feature("ProbeSplit3", [(0, 2000), (100, 2000)]),
        _feature("ProbeSplit3", [(120, 2000), (220, 2000)]),
        _feature("ProbeSplit3", [(3000, 2000), (3100, 2000)]),
        _feature(None, [(0, 1000), (100, 1000)]),
        _feature(None, [(110, 1000), (210, 1000)]),
        _feature("ProbeDiffA", [(0, 1500), (100, 1500)]),
        _feature("ProbeDiffB", [(110, 1500), (210, 1500)]),
    ]
    water.merge_by_name(features)


def test_probe_crossings_loop_and_share():
    water._crossings_with_circle(
        np.array([[-3000.0, 1000.0], [3000.0, 1000.0]], dtype=float),
        2000.0,
    )

    ys = np.arange(-1000.0, 1000.0 + 1.0, 50.0)
    left = np.column_stack([np.full_like(ys, -500.0), ys])
    top_x = np.arange(-450.0, 500.0 + 1.0, 50.0)
    top = np.column_stack([top_x, np.full_like(top_x, 1000.0)])
    right_y = np.arange(950.0, -1000.0 - 1.0, -50.0)
    right = np.column_stack([np.full_like(right_y, 500.0), right_y])
    u_shape = np.vstack([left, top, right])
    water._detect_loop(u_shape)

    grid = _PlaneGrid(slope=0.05)
    share_features = [
        _feature("ProbeShare1", [(0, 0), (100, 0)]),
        _feature("ProbeShare2", [(100, 500), (0, 500)]),
        _feature("ProbeShare3", [(100, -500), (0, -500)]),
    ]
    water.flow_convention_share(share_features, grid, _EPSG, min_drop_m=1.0)

    conf_a = _feature("ProbeConfA", [(-500, 1000), (500, 1000)])
    conf_b = _feature("ProbeConfB", [(0, 500), (0, 1500)])
    water.find_confluences(
        [conf_a, conf_b],
        site_xy=_SITE,
        epsg=_EPSG,
        radius_m=8000.0,
    )


def test_probe_measure_feature():
    crossing = _feature("ProbeCrossing", [(-5000, 1000), (5000, 1000)])
    water.measure_feature(
        crossing,
        site_xy=_SITE,
        lat=_LAT,
        lon=_LON,
        epsg=_EPSG,
        grid=None,
    )

    theta = np.linspace(-0.7, 0.7, 15)
    bend_offsets = [(1000.0 * float(np.sin(t)), 1000.0 * float(np.cos(t))) for t in theta]
    bend = _feature("ProbeBendInner", bend_offsets)
    water.measure_feature(
        bend,
        site_xy=_SITE,
        lat=_LAT,
        lon=_LON,
        epsg=_EPSG,
        grid=None,
    )

    straight = _feature(
        "ProbeStraight",
        [(-1500, 500), (-750, 500), (0, 500), (750, 500), (1500, 500)],
    )
    water.measure_feature(
        straight,
        site_xy=_SITE,
        lat=_LAT,
        lon=_LON,
        epsg=_EPSG,
        grid=None,
    )

    gate = _feature("ProbeGate", [(0, 0), (5000, 0), (9000, 0)])
    water.measure_feature(
        gate,
        site_xy=_SITE,
        lat=_LAT,
        lon=_LON,
        epsg=_EPSG,
        grid=_PlaneGrid(slope=0.0),
    )

    hidden = _feature(
        "ProbeHidden",
        [(0, 200), (100, 200)],
        tags={"tunnel": "culvert"},
    )
    water.measure_feature(
        hidden,
        site_xy=_SITE,
        lat=_LAT,
        lon=_LON,
        epsg=_EPSG,
        grid=None,
    )


def test_probe_measure_water():
    # Склейка кусков одной реки до измерения.
    split_payload = {
        "elements": [
            _way_element(20001, "ProbeSplitRiver", [(-600, 150), (-300, 150)]),
            _way_element(20002, "ProbeSplitRiver", [(-290, 150), (0, 150)]),
        ]
    }
    water.measure_water(
        _LAT,
        _LON,
        epsg=_EPSG,
        grid=None,
        site_xy=_SITE,
        radius_m=8000,
        allow_network=False,
        payload=split_payload,
    )

    # Слияние двух разных водотоков.
    conf_payload = {
        "elements": [
            _way_element(20101, "ProbeConfA", [(-500, 1000), (500, 1000)]),
            _way_element(20102, "ProbeConfB", [(0, 500), (0, 1500)]),
        ]
    }
    water.measure_water(
        _LAT,
        _LON,
        epsg=_EPSG,
        grid=None,
        site_xy=_SITE,
        radius_m=8000,
        allow_network=False,
        payload=conf_payload,
    )

    # Локальное направление DEM против OSM при глобальной доле согласия > 0.6.
    target_offsets = [(-1500 + 500 * k, 0) for k in range(7)]
    flow_payload = {
        "elements": [
            _way_element(20201, "ProbeFlowTarget", target_offsets),
            _way_element(20202, "ProbeFlowOther1", [(1500, 500), (-1500, 500)]),
            _way_element(20203, "ProbeFlowOther2", [(1500, -500), (-1500, -500)]),
        ]
    }
    water.measure_water(
        _LAT,
        _LON,
        epsg=_EPSG,
        grid=_PlaneGrid(slope=0.05),
        site_xy=_SITE,
        radius_m=8000,
        allow_network=False,
        payload=flow_payload,
    )
>>>
<<<FILE bugs.json
{
  "REQ-0002#C2": "В merge_by_name поле ways для нескольких разорванных цепочек считается накопительно: для двух далёких кусков одной реки получаются линии с ways=1 и ways=2 при двух исходных кусках. Сумма ways превышает число исходных ways.",
  "REQ-0004#C1": "_crossings_with_circle пропускает отрезок, если оба его конца вне окружности, даже когда отрезок-хорда пересекает окружность дважды: условие (da-radius)*(db-radius) > 0 отбрасывает такой случай.",
  "REQ-0004#C2": "Из-за пропуска хорд measure_feature берёт концы всей линии вместо пересечений с кругом 2 км; для длинного отрезка, проходящего через круг при обоих внешних концах, in_mountain и out_mountain оказываются горами концов, а не точек входа/выхода.",
  "REQ-0008#C2": "_water_mouth ограничивает closure_index снизу нулём: closure_index = max(0, 1 - min(width, 4000)/4000), тогда как документация задаёт 1 - width/4000. При width_m=6000 результат равен 0 вместо -0.5.",
  "REQ-0009#C1": "measure_feature вызывает _line_of_sight(grid, np.zeros(2), ...) вместо абсолютной точки site_xy. grid.point_value ожидает UTM-координаты, поэтому старт попадает вне сетки, и outflow_visible становится None даже на валидном плоском рельефе.",
  "REQ-0012#C1": "measure_water после measure_feature перезаписывает локальное поле flow_agree значением flow_share >= 0.6. Поэтому при несовпадающих flow_dem_dir и flow_osm_dir локальное согласие False подменяется глобальным True (или наоборот)."
}
>>>

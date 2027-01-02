<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 90607, "completion_tokens": 34007, "total_tokens": 124614, "prompt_tokens_details": {"cached_tokens": 82176}, "completion_tokens_details": {"reasoning_tokens": 25458}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.02191538, "allowance": 0.01314923, "tokens": {"input": 8431, "output": 34007, "reasoning": 25458, "cache_read": 82176, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Точки пересечения ломаной с окружностью должны находиться для каждого отрезка, включая отрезок, оба конца которого лежат вне окружности, но сам отрезок её пересекает.",
    "source": "src/geosite/water.py: _crossings_with_circle; README — вход и выход воды по кругу 2 км; docs/calc/invariants.md — I-07a",
    "claims": [
      {
        "id": "C1",
        "text": "Для каждого вызова _crossings_with_circle все математические пересечения отрезков с окружностью присутствуют в результате, лишних точек нет.",
        "expect": [
          {
            "match": {
              "event": "WATER.CIRCLE",
              "detail.checked": true
            },
            "min": 1
          },
          {
            "none": {
              "event": "WATER.CIRCLE",
              "detail.bad": true
            }
          }
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "Длина русла внутри круга заданного радиуса должна считаться как фактическая длина частей отрезков, лежащих внутри круга.",
    "source": "src/geosite/water.py: _coverage_m; docs/calc/invariants.md — length_2km_m и I-07a",
    "claims": [
      {
        "id": "C1",
        "text": "Значение _coverage_m совпадает с длиной пересечения ломаной с кругом в пределах 1 м.",
        "expect": [
          {
            "match": {
              "event": "WATER.COVERAGE",
              "detail.checked": true
            },
            "min": 1
          },
          {
            "none": {
              "event": "WATER.COVERAGE",
              "detail.bad": true
            }
          }
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "Ближайшее расстояние до береговой линии должно измеряться до геометрии берега, а не только до отдельных вершин.",
    "source": "src/geosite/water.py: _coast_distance_m и nearest_coast_m; README — расстояние до берега и приливность",
    "claims": [
      {
        "id": "C1",
        "text": "На малых контрольных береговых линиях _coast_distance_m не завышает расстояние из-за пропуска отрезков между вершинами.",
        "expect": [
          {
            "match": {
              "event": "COAST.DISTANCE",
              "detail.checked": true
            },
            "min": 1
          },
          {
            "none": {
              "event": "COAST.DISTANCE",
              "detail.bad": true
            }
          }
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "Конец русла внутри острова-дыры водоёма не должен считаться входом в водоём: остров внутри озера — суша.",
    "source": "src/geosite/water.py: find_waterbody_links и Feature.holes; docs/calc/water_share.md — площадь за вычетом дыр",
    "claims": [
      {
        "id": "C1",
        "text": "find_waterbody_links не создаёт ссылку входа в водоём, если конец линии лежит в дыре контура.",
        "expect": [
          {
            "match": {
              "event": "WATER.LINK",
              "detail.checked": true
            },
            "min": 1
          },
          {
            "none": {
              "event": "WATER.LINK",
              "detail.bad": true
            }
          }
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "Видимость ухода воды должна проверяться из точки участка с глазом 2 м, а не из другой точки координатной системы.",
    "source": "README — «Видимость ухода воды: прямая видимость по рельефу из точки с глазом 2 м»; src/geosite/water.py: _line_of_sight",
    "claims": [
      {
        "id": "C1",
        "text": "Все вызовы _line_of_sight для выхода воды из круга 8 км имеют длину луча не больше 9 км.",
        "expect": [
          {
            "match": {
              "event": "WATER.LOS",
              "detail.checked": true
            },
            "min": 1
          },
          {
            "none": {
              "event": "WATER.LOS",
              "detail.suspicious_span": true
            }
          }
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "Если борт не найден в пределах 3 км и сторона помечена как упёршаяся в предел, её ширина должна приниматься равной 3 км; при двух таких сторонах ширина равна 6 км.",
    "source": "docs/calc/water_mouth.md — пункт 2, раздел «Предел замера и флаг width_capped»",
    "claims": [
      {
        "id": "C1",
        "text": "При capped_sides == 2 полная ширина долины равна 6000 м, а не частично измеренной величине.",
        "expect": [
          {
            "match": {
              "event": "WATER.MOUTH.CAP",
              "detail.checked": true
            },
            "min": 1
          },
          {
            "none": {
              "event": "WATER.MOUTH.CAP",
              "detail.cap2_width_bad": true
            }
          }
        ]
      }
    ]
  },
  "REQ-0007": {
    "text": "У водных врат enclosure, closure_index, closure_confidence и width_capped должны следовать зафиксированным в документации формулам и порогам.",
    "source": "docs/calc/water_mouth.md — шаги 4–7; docs/calc/invariants.md — I-10",
    "claims": [
      {
        "id": "C1",
        "text": "closure_index = enclosure / (1 + enclosure), при двух упорах значение null/flat_valley, уверенность соответствует порогам, width_capped согласован с capped_sides.",
        "expect": [
          {
            "match": {
              "event": "WATER.MOUTH.CONTRACT",
              "detail.checked": true
            },
            "min": 1
          },
          {
            "none": {
              "event": "WATER.MOUTH.CONTRACT",
              "detail.contract_bad": true
            }
          }
        ]
      }
    ]
  },
  "REQ-0008": {
    "text": "У площадного контура водоёма не должно быть речных полей: входа/выхода, изгиба, петли, направления течения и водных врат.",
    "source": "src/geosite/water.py: _measure_waterbody и is_watercourse; docs/calc/invariants.md — контуры водоёмов E-018",
    "claims": [
      {
        "id": "C1",
        "text": "Для geom == area речные поля (вход/выход, изгиб, петля, направление течения, водные врата) остаются None или пустыми, а geom равен area.",
        "expect": [
          {
            "match": {
              "event": "WATER.AREA",
              "detail.clean": true
            },
            "min": 1
          },
          {
            "none": {
              "event": "WATER.AREA",
              "detail.clean": false
            }
          }
        ]
      }
    ]
  },
  "REQ-0009": {
    "text": "Если участок находится внутри острова-дыры водоёма, site_inside не должен считать его находящимся внутри воды: дыра — суша.",
    "source": "docs/calc/water_share.md — площадь считается за вычетом дыр, остров внутри озера — суша; поле WaterMetrics.site_inside",
    "claims": [
      {
        "id": "C1",
        "text": "При нахождении точки участка в дыре контура site_inside не равен true.",
        "expect": [
          {
            "match": {
              "event": "WATER.AREA.SITE",
              "detail.checked": true
            },
            "min": 1
          },
          {
            "none": {
              "event": "WATER.AREA.SITE",
              "detail.bad": true
            }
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

import numpy as np
from pyproj import Transformer

from probe import emit

_SEEN: set[tuple[str, str]] = set()


def _arg(args, name, pos=None, default=None):
    if isinstance(args, dict):
        if name in args:
            return args[name]
        kw = args.get("kwargs")
        if isinstance(kw, dict) and name in kw:
            return kw[name]
        inner = args.get("args")
        if isinstance(inner, dict) and name in inner:
            return inner[name]
        if pos is not None:
            if pos in args:
                return args[pos]
            if str(pos) in args:
                return args[str(pos)]
            if isinstance(inner, (list, tuple)) and len(inner) > pos:
                return inner[pos]
    elif isinstance(args, (list, tuple)):
        if pos is not None and len(args) > pos:
            return args[pos]
    return default


def _record(event: str, req: list[str], detail: dict, bad: bool) -> None:
    kind = "bad" if bad else "good"
    key = (event, kind)
    if key in _SEEN:
        return
    _SEEN.add(key)
    emit(event, req=req, detail=detail)


def _crs_str(crs) -> str:
    if crs is None:
        raise ValueError("crs is None")
    if isinstance(crs, int):
        return f"EPSG:{crs}"
    text = str(crs)
    if text.isdigit():
        return f"EPSG:{text}"
    return text


def _transform_lonlat(points, crs) -> np.ndarray:
    points = list(points or [])
    if not points:
        return np.empty((0, 2), dtype=float)
    transformer = Transformer.from_crs("EPSG:4326", _crs_str(crs), always_xy=True)
    lons = np.array([float(p[0]) for p in points], dtype=float)
    lats = np.array([float(p[1]) for p in points], dtype=float)
    xs, ys = transformer.transform(lons, lats)
    return np.column_stack([np.asarray(xs, dtype=float), np.asarray(ys, dtype=float)])


def _point_in_ring(x: float, y: float, ring) -> bool:
    ring = list(ring or [])
    if len(ring) < 3:
        return False
    inside = False
    n = len(ring)
    for i in range(n):
        x1, y1 = float(ring[i][0]), float(ring[i][1])
        x2, y2 = float(ring[(i + 1) % n][0]), float(ring[(i + 1) % n][1])
        if (y1 > y) != (y2 > y):
            xin = (x2 - x1) * (y - y1) / (y2 - y1 + 1e-15) + x1
            if x < xin:
                inside = not inside
    return inside


def prove_crossings(args, result) -> None:
    try:
        raw_pts = _arg(args, "pts", 0)
        radius = float(_arg(args, "radius", 1))
        if raw_pts is None:
            return
        pts = np.asarray(raw_pts, dtype=float)
        if pts.ndim != 2 or len(pts) < 2:
            return

        expected: list[np.ndarray] = []
        for a, b in zip(pts[:-1], pts[1:]):
            d = b - a
            aa = float(np.dot(d, d))
            if aa < 1e-18:
                continue
            bb = 2.0 * float(np.dot(a, d))
            cc = float(np.dot(a, a)) - radius * radius
            disc = bb * bb - 4.0 * aa * cc
            if disc < -1e-6:
                continue
            sq = math.sqrt(max(0.0, disc))
            roots = [(-bb - sq) / (2.0 * aa), (-bb + sq) / (2.0 * aa)]
            for t in roots:
                if -1e-9 <= t <= 1.0 + 1e-9:
                    tt = min(1.0, max(0.0, t))
                    p = a + d * tt
                    if all(float(np.hypot(*(p - q))) > 1e-3 for q in expected):
                        expected.append(p)

        reported: list[np.ndarray] = []
        for item in result or []:
            arr = np.asarray(item, dtype=float).reshape(-1)
            if arr.size >= 2:
                reported.append(arr[:2])

        all_found = all(
            any(float(np.hypot(*(e - r))) <= 0.25 for r in reported)
            for e in expected
        )
        no_extra = all(
            any(float(np.hypot(*(r - e))) <= 0.25 for e in expected)
            for r in reported
        )
        bad = not (all_found and no_extra)
        _record(
            "WATER.CIRCLE",
            ["REQ-0001"],
            {
                "checked": True,
                "expected_count": len(expected),
                "reported_count": len(reported),
                "bad": bool(bad),
            },
            bad=bool(bad),
        )
    except Exception:
        return


def prove_coverage(args, result) -> None:
    try:
        coords = _arg(args, "coords", 0)
        if not coords or len(coords) < 2:
            return
        site_raw = _arg(args, "site_xy", 1)
        crs = _arg(args, "crs", 2)
        radius = float(_arg(args, "radius_m", 3, 2000.0))
        if site_raw is None or crs is None:
            return
        site_xy = np.asarray(site_raw, dtype=float).reshape(-1)[:2]
        if site_xy.size < 2 or not np.isfinite(site_xy).all():
            return

        pts = _transform_lonlat(coords, crs) - site_xy
        r2 = radius * radius
        expected = 0.0
        for a, b in zip(pts[:-1], pts[1:]):
            d = b - a
            aa = float(np.dot(d, d))
            if aa < 1e-18:
                continue
            seg_len = math.sqrt(aa)
            bb = 2.0 * float(np.dot(a, d))
            cc = float(np.dot(a, a)) - r2
            disc = bb * bb - 4.0 * aa * cc
            if disc < 0.0:
                mid = (a + b) * 0.5
                if float(np.dot(mid, mid)) <= r2:
                    expected += seg_len
                continue
            sq = math.sqrt(disc)
            t0 = (-bb - sq) / (2.0 * aa)
            t1 = (-bb + sq) / (2.0 * aa)
            lo = max(0.0, min(t0, t1))
            hi = min(1.0, max(t0, t1))
            if hi > lo:
                expected += seg_len * (hi - lo)

        reported = float(result) if result is not None else 0.0
        error = abs(reported - expected)
        bad = error > 1.0
        _record(
            "WATER.COVERAGE",
            ["REQ-0002"],
            {
                "checked": True,
                "reported_m": round(reported, 3),
                "expected_m": round(expected, 3),
                "error_m": round(error, 3),
                "bad": bool(bad),
            },
            bad=bool(bad),
        )
    except Exception:
        return


def prove_coast_distance(args, result) -> None:
    try:
        coast = _arg(args, "coast", 0) or []
        points = _arg(args, "points", 1) or []
        total_vertices = sum(len(line) for line in coast)
        if not coast or not points or total_vertices > 20 or len(points) > 10:
            return

        radius_m = 6371008.8
        expected = None
        for lon_p, lat_p in points:
            lon_p = float(lon_p)
            lat_p = float(lat_p)
            lat0 = math.radians(lat_p)
            for line in coast:
                if not line:
                    continue
                if len(line) == 1:
                    pairs = [(line[0], line[0])]
                else:
                    pairs = list(zip(line[:-1], line[1:]))
                for p1, p2 in pairs:
                    coords = []
                    for lon, lat in (p1, p2):
                        dlon = math.radians(float(lon) - lon_p)
                        dlon = (dlon + math.pi) % (2.0 * math.pi) - math.pi
                        x = radius_m * dlon * math.cos(lat0)
                        y = radius_m * (math.radians(float(lat)) - lat0)
                        coords.append((x, y))
                    ax, ay = coords[0]
                    bx, by = coords[1]
                    dx, dy = bx - ax, by - ay
                    den = dx * dx + dy * dy
                    if den <= 1e-18:
                        dist = math.hypot(ax, ay)
                    else:
                        t = max(0.0, min(1.0, -(ax * dx + ay * dy) / den))
                        dist = math.hypot(ax + t * dx, ay + t * dy)
                    if expected is None or dist < expected:
                        expected = dist

        if expected is None:
            return
        reported = None if result is None else float(result)
        bad = reported is None or abs(reported - expected) > max(50.0, 0.05 * max(expected, 1.0))
        _record(
            "COAST.DISTANCE",
            ["REQ-0003"],
            {
                "checked": True,
                "reported_m": None if reported is None else round(reported, 3),
                "expected_m": round(expected, 3),
                "bad": bool(bad),
            },
            bad=bool(bad),
        )
    except Exception:
        return


def prove_waterbody_links(args, result) -> None:
    try:
        raw_features = _arg(args, "features", 0)
        if raw_features is None:
            return
        features = list(raw_features)
        site_raw = _arg(args, "site_xy", None)
        crs = _arg(args, "crs", None)
        if site_raw is None or crs is None:
            return
        site_xy = np.asarray(site_raw, dtype=float).reshape(-1)[:2]
        if site_xy.size < 2 or not np.isfinite(site_xy).all():
            return
        result = result or {}

        def label(feature, index: int) -> str:
            uid = getattr(feature, "uid", None) or getattr(feature, "key", None)
            if uid:
                return uid
            if hasattr(feature, "osm_id"):
                return (
                    f"osm-{getattr(feature, 'osm_type', 'way')}-"
                    f"{getattr(feature, 'osm_id')}-{index}"
                )
            return f"line-{index}"

        areas = []
        for index, feature in enumerate(features):
            if getattr(feature, "geom", "line") != "area":
                continue
            holes = getattr(feature, "holes", None) or []
            coords = getattr(feature, "coords", None) or []
            if not holes or len(coords) < 4:
                continue
            area_label = getattr(feature, "name", None) or label(feature, index)
            transformed_holes = []
            for hole in holes:
                ring = _transform_lonlat(hole, crs) - site_xy
                if len(ring) >= 3:
                    transformed_holes.append(ring)
            if transformed_holes:
                areas.append((area_label, transformed_holes))

        if not areas:
            return

        lines_present = any(
            getattr(feature, "geom", "line") == "line"
            and getattr(feature, "kind", None) in {"river", "stream", "canal"}
            and len(getattr(feature, "coords", None) or []) >= 2
            for feature in features
        )
        if not lines_present:
            return

        bad = False
        checked = False
        for index, feature in enumerate(features):
            if getattr(feature, "geom", "line") != "line":
                continue
            if getattr(feature, "kind", None) not in {"river", "stream", "canal"}:
                continue
            coords = getattr(feature, "coords", None) or []
            if len(coords) < 2:
                continue
            uid = label(feature, index)
            title = getattr(feature, "name", None) or uid
            ends = _transform_lonlat([coords[0], coords[-1]], crs) - site_xy
            entries = result.get(uid) or []
            for area_label, holes in areas:
                if area_label == title:
                    continue
                in_hole = any(
                    _point_in_ring(float(p[0]), float(p[1]), hole)
                    for p in ends
                    for hole in holes
                )
                if not in_hole:
                    continue
                checked = True
                if any(
                    isinstance(item, dict) and item.get("water") == area_label
                    for item in entries
                ):
                    bad = True

        if not checked:
            return
        _record(
            "WATER.LINK",
            ["REQ-0004"],
            {"checked": True, "bad": bool(bad)},
            bad=bool(bad),
        )
    except Exception:
        return


def prove_line_of_sight(args, result) -> None:
    try:
        start_raw = _arg(args, "start", 1)
        end_raw = _arg(args, "end", 2)
        if start_raw is None or end_raw is None:
            return
        start = np.asarray(start_raw, dtype=float).reshape(-1)[:2]
        end = np.asarray(end_raw, dtype=float).reshape(-1)[:2]
        if start.size < 2 or end.size < 2:
            return
        span = float(np.hypot(*(end - start)))
        suspicious = bool(span > 9000.0)
        _record(
            "WATER.LOS",
            ["REQ-0005"],
            {
                "checked": True,
                "span_m": round(span, 3),
                "suspicious_span": suspicious,
            },
            bad=suspicious,
        )
    except Exception:
        return


def prove_water_mouth(args, result) -> None:
    try:
        if not isinstance(result, dict):
            return

        capped_sides = int(result.get("capped_sides") or 0)
        width = float(result.get("width_m") or 0.0)
        cap2_bad = bool(capped_sides >= 2 and abs(width - 6000.0) > 1.0)
        _record(
            "WATER.MOUTH.CAP",
            ["REQ-0006"],
            {
                "checked": True,
                "capped_sides": capped_sides,
                "width_m": round(width, 3),
                "cap2_width_bad": cap2_bad,
            },
            bad=cap2_bad,
        )

        contract_bad = False
        width_capped = result.get("width_capped")
        if bool(width_capped) != bool(capped_sides > 0):
            contract_bad = True

        closure_index = result.get("closure_index")
        enclosure = result.get("enclosure")
        reason = result.get("closure_reason")
        if capped_sides >= 2:
            if closure_index is not None or reason != "flat_valley":
                contract_bad = True

        if closure_index is not None and enclosure is not None:
            c = float(closure_index)
            e = float(enclosure)
            if not (0.0 <= c < 1.0):
                contract_bad = True
            if abs(c - e / (1.0 + e)) > 0.002:
                contract_bad = True

        confidence = result.get("closure_confidence")
        if capped_sides > 0:
            if confidence != "low":
                contract_bad = True
        elif enclosure is not None:
            e = float(enclosure)
            if e < 0.045 and confidence != "low":
                contract_bad = True
            elif 0.055 <= e < 0.195 and confidence != "medium":
                contract_bad = True
            elif e > 0.205 and confidence != "high":
                contract_bad = True

        _record(
            "WATER.MOUTH.CONTRACT",
            ["REQ-0007"],
            {
                "checked": True,
                "capped_sides": capped_sides,
                "enclosure": None if enclosure is None else float(enclosure),
                "closure_index": None if closure_index is None else float(closure_index),
                "closure_confidence": confidence,
                "contract_bad": bool(contract_bad),
            },
            bad=bool(contract_bad),
        )
    except Exception:
        return


def prove_measure_feature(args, result) -> None:
    try:
        feature = _arg(args, "feature", 0)
        if feature is None or result is None:
            return
        if getattr(feature, "geom", "line") != "area":
            return

        forbidden = [
            "in_mountain", "out_mountain", "bend", "bend_kind",
            "curvature_radius_m", "straight_at_site", "water_mouth",
            "outflow_visible", "flow_dem_dir", "flow_osm_dir",
            "flow_agree", "flow_chosen", "flow_rule", "flow_confidence",
            "dem_slope_m_per_km", "dem_slope_snr", "dem_reason",
            "loop", "site_position", "between_branches",
        ]
        clean = getattr(result, "geom", None) == "area"
        for name in forbidden:
            if getattr(result, name, None) is not None:
                clean = False
        if getattr(result, "confluences", None) not in (None, []):
            clean = False

        _record(
            "WATER.AREA",
            ["REQ-0008"],
            {"checked": True, "clean": bool(clean)},
            bad=not clean,
        )
    except Exception:
        pass

    try:
        feature = _arg(args, "feature", 0)
        if feature is None or result is None:
            return
        if getattr(feature, "geom", "line") != "area":
            return

        holes = getattr(feature, "holes", None) or []
        if not holes:
            return
        site_raw = _arg(args, "site_xy", None)
        crs = _arg(args, "crs", None)
        if site_raw is None or crs is None:
            return
        site_xy = np.asarray(site_raw, dtype=float).reshape(-1)[:2]
        if site_xy.size < 2 or not np.isfinite(site_xy).all():
            return

        in_hole = False
        for hole in holes:
            ring = _transform_lonlat(hole, crs) - site_xy
            if _point_in_ring(0.0, 0.0, ring):
                in_hole = True
                break

        site_inside = getattr(result, "site_inside", None)
        bad = bool(in_hole and site_inside is True)
        _record(
            "WATER.AREA.SITE",
            ["REQ-0009"],
            {"checked": True, "in_hole": bool(in_hole), "bad": bad},
            bad=bad,
        )
    except Exception:
        return


PROVE = {
    "geosite.water:_crossings_with_circle": prove_crossings,
    "geosite.water:_coverage_m": prove_coverage,
    "geosite.water:_coast_distance_m": prove_coast_distance,
    "geosite.water:find_waterbody_links": prove_waterbody_links,
    "geosite.water:_line_of_sight": prove_line_of_sight,
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:measure_feature": prove_measure_feature,
}
>>>

<<<FILE test_scenario.py
from __future__ import annotations

import numpy as np
from pyproj import Transformer

from geosite import water

LAT = 51.5138
LON = -0.0984
CRS = 32630

_TO_UTM = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
_FROM_UTM = Transformer.from_crs("EPSG:32630", "EPSG:4326", always_xy=True)
_SITE_X, _SITE_Y = _TO_UTM.transform(LON, LAT)
_SITE_XY = np.array([_SITE_X, _SITE_Y], dtype=float)


def _lonlat(dx: float, dy: float) -> tuple[float, float]:
    lon, lat = _FROM_UTM.transform(_SITE_X + dx, _SITE_Y + dy)
    return float(lon), float(lat)


class _FlatGrid:
    def point_value(self, x, y):
        return 0.0


class _EdgeFlatGrid:
    def __init__(self, site_y: float):
        self.site_y = float(site_y)

    def point_value(self, x, y):
        if y < self.site_y - 500.0:
            return float("nan")
        return 0.0


def test_probe_crossings_chord():
    pts = np.array([[-3000.0, 1500.0], [3000.0, 1500.0]])
    water._crossings_with_circle(pts, 2000.0)


def test_probe_coverage_inside_radius():
    coords = [_lonlat(-3000.0, 0.0), _lonlat(3000.0, 0.0)]
    water._coverage_m(coords, _SITE_XY, CRS, 2000.0)


def test_probe_coast_segment():
    water._coast_distance_m(
        [[(0.0, 0.0), (1.0, 0.0)]],
        [(0.5, 0.0)],
    )


def _area_and_line():
    outer_offsets = [
        (-500.0, -500.0), (500.0, -500.0), (500.0, 500.0),
        (-500.0, 500.0), (-500.0, -500.0),
    ]
    hole_offsets = [
        (-200.0, -200.0), (200.0, -200.0), (200.0, 200.0),
        (-200.0, 200.0), (-200.0, -200.0),
    ]
    outer = [_lonlat(x, y) for x, y in outer_offsets]
    hole = [_lonlat(x, y) for x, y in hole_offsets]
    line = [_lonlat(-1000.0, 0.0), _lonlat(0.0, 0.0)]

    area = water.Feature(
        osm_id=9101,
        osm_type="relation",
        name="Probe Lake",
        kind="lake",
        tags={"natural": "water"},
        coords=outer,
        closed=True,
        geom="area",
        holes=[hole],
        source="osm_relation",
    )
    stream = water.Feature(
        osm_id=9102,
        osm_type="way",
        name="Probe Stream",
        kind="stream",
        tags={"waterway": "stream"},
        coords=line,
        closed=False,
        geom="line",
    )
    return area, stream


def test_probe_waterbody_hole():
    area, stream = _area_and_line()
    water.find_waterbody_links(
        [area, stream],
        site_xy=_SITE_XY,
        crs=CRS,
        radius_m=8000.0,
    )


def test_probe_area_fields_and_site_inside_hole():
    area, _ = _area_and_line()
    water.measure_feature(
        area,
        site_xy=_SITE_XY,
        lat=LAT,
        lon=LON,
        crs=CRS,
        grid=_FlatGrid(),
    )


def test_probe_visibility_start():
    offsets = [
        (-9000.0, 0.0), (-5000.0, 0.0), (-1000.0, 0.0),
        (1000.0, 0.0), (5000.0, 0.0), (9000.0, 0.0),
    ]
    coords = [_lonlat(x, y) for x, y in offsets]
    feature = water.Feature(
        osm_id=9201,
        osm_type="way",
        name="Probe River",
        kind="river",
        tags={"waterway": "river"},
        coords=coords,
        closed=False,
        geom="line",
    )
    water.measure_feature(
        feature,
        site_xy=_SITE_XY,
        lat=LAT,
        lon=LON,
        crs=CRS,
        grid=_FlatGrid(),
    )


def test_probe_mouth_grid_edge():
    grid = _EdgeFlatGrid(_SITE_Y)
    water._water_mouth(
        grid,
        exit_pt=np.array([0.0, 0.0]),
        flow_pt=np.array([-1000.0, 0.0]),
        site_xy=_SITE_XY,
        offset_deg=0.0,
        max_steps=60,
        step_m=50.0,
    )
>>>

<<<FILE bugs.json
{
  "REQ-0001#C1": "_crossings_with_circle пропускает отрезок, если оба его конца вне окружности: условие (da - r) * (db - r) > 0 отбрасывает и хорду, пересекающую круг дважды. В результате не находятся реальные вход и выход русла.",
  "REQ-0002#C1": "_coverage_m относит весь отрезок к кругу или вне круга по его середине и не отсекает отрезок по границе круга. Длина русла внутри круга получается неверной.",
  "REQ-0003#C1": "_coast_distance_m берёт не более 40 вершин каждой береговой линии и считает расстояние только до этих вершин, а не до отрезков берега. Ближайшая точка берега между вершинами теряется, расстояние завышается.",
  "REQ-0004#C1": "find_waterbody_links строит Polygon(ring) только по внешнему кольцу и не вычитает holes. Конец русла внутри острова-дыры ошибочно считается входом в водоём.",
  "REQ-0005#C1": "measure_feature вызывает _line_of_sight(grid, np.zeros(2), exit_abs), хотя сетка и точка выхода заданы в абсолютных координатах UTM. Луч начинается из (0, 0), а не из site_xy, и видимость ухода воды считается не из точки участка.",
  "REQ-0006#C1": "_water_mouth считает обрыв сетки (grid_edge) упором в предел, но оставляет уже набранную часть ширины вместо 3000 м. При capped_sides == 2 ширина может быть меньше 6000 м, хотя обе стороны должны быть записаны как предел 3 км.",
  "REQ-0009#C1": "_measure_waterbody вычисляет site_inside через _point_in_poly только по внешнему кольцу и не учитывает hole_pts. Точка участка внутри острова-дыры получает site_inside: true, хотя остров — суша."
}
>>>

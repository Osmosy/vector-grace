<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 85948, "completion_tokens": 10541, "total_tokens": 96489, "prompt_tokens_details": {"cached_tokens": 77312}, "completion_tokens_details": {"reasoning_tokens": 2252}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00785194, "allowance": 0.00471116, "tokens": {"input": 8636, "output": 10541, "reasoning": 2252, "cache_read": 77312, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Площадное отношение OSM собирается целиком: все внешние кольца склеиваются в MultiPolygon, внутренние вычитаются; части отношения не должны молча отбрасываться.",
    "source": "docs/calc/water_share.md, раздел «Как считается теперь», пп. 1–2; README.md, раздел «Вода» (отношение natural=water, 89 членов, 88 полигонов)",
    "claims": [
      {
        "id": "C1",
        "text": "Если отношение состоит из нескольких замкнутых непересекающихся внешних колец внутри круга выборки, после разбора присутствуют все эти площадные части, а не только первые несколько.",
        "expect": [
          {"match": {"event": {"eq": "R0001.CHECK"}}, "min": 1},
          {"none": {"event": {"eq": "R0001.VIOLATION"}}}
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "Длина русла в круге 2 км (length_2km_m) — это фактическая длина частей русла внутри круга, а не оценка по положению середины отрезков.",
    "source": "docs/calc/invariants.md, I-07: length_2km_m — длина русла в круге 2 км; water.py: _coverage_m — «Сколько метров русла лежит в радиусе участка»",
    "claims": [
      {
        "id": "C1",
        "text": "Для каждого отрезка русла учитывается его доля, лежащая внутри круга; сумма не должна расходиться с точной длиной внутри круга более чем на 1 м.",
        "expect": [
          {"match": {"event": {"eq": "R0002.CHECK"}}, "min": 1},
          {"none": {"event": {"eq": "R0002.VIOLATION"}}}
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "Расстояние до береговой линии — ближайшее расстояние до самой ломаной берега, а не только до части её вершин.",
    "source": "water.py: nearest_coast_m — «Ближайшее расстояние до береговой линии»; README.md: приливность воды ближе километра к берегу",
    "claims": [
      {
        "id": "C1",
        "text": "Для прямого участка берега расстояние от точки до береговой ломаной измеряется до отрезка, в том числе когда ближайшая точка лежит между вершинами.",
        "expect": [
          {"match": {"event": {"eq": "R0003.CHECK"}}, "min": 1},
          {"none": {"event": {"eq": "R0003.VIOLATION"}}}
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "Функция пересечения ломаной с окружностью возвращает все точки пересечения, включая случаи, когда оба конца отрезка лежат снаружи окружности, а сам отрезок проходит через круг.",
    "source": "water.py: _crossings_with_circle — «Точки пересечения ломаной с окружностью радиуса radius»; docs/calc/invariants.md, I-07 (вход и выход воды по кругу 2 км)",
    "claims": [
      {
        "id": "C1",
        "text": "Для хорды с концами вне круга возвращаются обе точки её пересечения с окружностью.",
        "expect": [
          {"match": {"event": {"eq": "R0004.CHECK"}}, "min": 1},
          {"none": {"event": {"eq": "R0004.VIOLATION"}}}
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "Поле flow_agree у водотока сравнивает направление, полученное по рельефу, с направлением по OSM и не подменяется общей долей согласных кусков по всей выборке.",
    "source": "README.md, раздел «Вода»: расхождение рельефа с направлением по OSM должно записываться как расхождение; water.py: flow_dem_dir, flow_osm_dir, flow_agree, flow_ways_share",
    "claims": [
      {
        "id": "C1",
        "text": "Если у объекта есть и flow_dem_dir, и flow_osm_dir, значение flow_agree равно истинности их совпадения.",
        "expect": [
          {"match": {"event": {"eq": "R0005.CHECK"}}, "min": 1},
          {"none": {"event": {"eq": "R0005.VIOLATION"}}}
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "Остров внутри водоёма — суша: при определении site_inside дыры контура должны исключаться из площади воды.",
    "source": "docs/calc/water_share.md, п. 4: «остров внутри озера — суша»; water.py: WaterMetrics.site_inside",
    "claims": [
      {
        "id": "C1",
        "text": "Если участок находится внутри внешнего кольца водоёма, но одновременно внутри кольца-дыры (острова), site_inside должно быть false.",
        "expect": [
          {"match": {"event": {"eq": "R0006.CHECK"}}, "min": 1},
          {"none": {"event": {"eq": "R0006.VIOLATION"}}}
        ]
      }
    ]
  },
  "REQ-0007": {
    "text": "Водные врата при упоре замера в предел: при двух упёршихся сторонах closure_index отсутствует с причиной flat_valley, а при любом упоре уверенность равна low; closure_index лежит в [0, 1).",
    "source": "docs/calc/water_mouth.md, пп. 2, 6, 7 и раздел «Предел замера и флаг width_capped»",
    "claims": [
      {
        "id": "C1",
        "text": "Результат расчёта врат не нарушает правила для capped_sides, closure_reason, closure_index и closure_confidence.",
        "expect": [
          {"match": {"event": {"eq": "R0007.CHECK"}}, "min": 1},
          {"none": {"event": {"eq": "R0007.VIOLATION"}}}
        ]
      }
    ]
  },
  "REQ-0008": {
    "text": "Петлёй считается только участок русла, одновременно удовлетворяющий трём условиям: отношение длины к разрыву не меньше 3, суммарный поворот не меньше 180° и площадь кольца не меньше 0.05·gap².",
    "source": "README.md, таблица «Вода», строка «Петля или изгиб»; docs/calc/invariants.md, I-07b",
    "claims": [
      {
        "id": "C1",
        "text": "Флаг is_loop выставляется только при выполнении всех трёх порогов и не пропускается при их существенном превышении.",
        "expect": [
          {"match": {"event": {"eq": "R0008.CHECK"}}, "min": 1},
          {"none": {"event": {"eq": "R0008.VIOLATION"}}}
        ]
      }
    ]
  },
  "REQ-0009": {
    "text": "Труба — свойство всей линии: при hidden_share ≥ 0.8 вода невидима (visible: false).",
    "source": "README.md, раздел «Вода»: «скрытая вода ... труба — свойство всей линии (hidden_share ≥ 0.8)»; вода в таблице: visible",
    "claims": [
      {
        "id": "C1",
        "text": "Ни у одного измеренного объекта с hidden_share ≥ 0.8 поле visible не остаётся истинным или отсутствующим.",
        "expect": [
          {"match": {"event": {"eq": "R0009.CHECK"}}, "min": 1},
          {"none": {"event": {"eq": "R0009.VIOLATION"}}}
        ]
      }
    ]
  },
  "REQ-0010": {
    "text": "У реки (линейного русла) с одним именем в результате должна быть одна запись; остальные куски того же русла учитываются в pieces, а не дублируют запись.",
    "source": "README.md, раздел «Вода»: «у реки одна запись»; water.py: _one_entry_per_name — «Одна река — одна запись»",
    "claims": [
      {
        "id": "C1",
        "text": "В результате measure_water нет двух линейных русловых записей (river/stream/canal/culvert) с одинаковым непустым name.",
        "expect": [
          {"match": {"event": {"eq": "R0010.CHECK"}}, "min": 1},
          {"none": {"event": {"eq": "R0010.VIOLATION"}}}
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

_TRANSFORMERS: dict[str, object] = {}


def _transformer(src: str, dst: str):
    key = f"{src}->{dst}"
    tr = _TRANSFORMERS.get(key)
    if tr is None:
        from pyproj import Transformer

        tr = Transformer.from_crs(src, dst, always_xy=True)
        _TRANSFORMERS[key] = tr
    return tr


def _polyline_point_inside(x: float, y: float, poly: np.ndarray) -> bool:
    inside = False
    n = len(poly)
    if n < 3:
        return False
    for i in range(n):
        x1, y1 = float(poly[i][0]), float(poly[i][1])
        x2, y2 = float(poly[(i + 1) % n][0]), float(poly[(i + 1) % n][1])
        if (y1 > y) != (y2 > y):
            xin = (x2 - x1) * (y - y1) / (y2 - y1 + 1e-30) + x1
            if x < xin:
                inside = not inside
    return inside


def _point_segment_distance(p: np.ndarray, a: np.ndarray, b: np.ndarray) -> float:
    d = b - a
    denom = float(np.dot(d, d))
    if denom <= 1e-18:
        return float(np.hypot(*(p - a)))
    t = float(np.dot(p - a, d) / denom)
    t = max(0.0, min(1.0, t))
    proj = a + d * t
    return float(np.hypot(*(p - proj)))


def _circle_crossings_exact(pts: np.ndarray, radius: float) -> int:
    roots: list[np.ndarray] = []
    r2 = float(radius) ** 2
    for a, b in zip(pts[:-1], pts[1:]):
        d = b - a
        A = float(np.dot(d, d))
        if A <= 1e-18:
            continue
        B = 2.0 * float(np.dot(a, d))
        C = float(np.dot(a, a)) - r2
        disc = B * B - 4.0 * A * C
        if disc < -1e-7:
            continue
        disc = max(0.0, disc)
        sq = math.sqrt(disc)
        ts = [(-B - sq) / (2.0 * A)]
        if sq > 1e-9:
            ts.append((-B + sq) / (2.0 * A))
        for t in ts:
            if -1e-9 <= t <= 1.0 + 1e-9:
                tc = max(0.0, min(1.0, t))
                point = a + d * tc
                if not any(float(np.hypot(*(point - old))) <= 1e-3 for old in roots):
                    roots.append(point)
    return len(roots)


def prove_parse_features(args, result):
    try:
        payload = args.get("payload") or {}
        lat = args.get("lat")
        lon = args.get("lon")
        if lat is None or lon is None or not isinstance(payload, dict):
            return
        expected = 0
        for el in payload.get("elements") or []:
            if el.get("type") != "relation":
                continue
            members = el.get("members") or []
            if not members:
                continue
            rings = []
            applicable = True
            for member in members:
                if member.get("type") != "way":
                    applicable = False
                    break
                role = (member.get("role") or "").lower()
                if role not in {"", "outer"}:
                    applicable = False
                    break
                geom = member.get("geometry") or []
                if len(geom) < 4:
                    applicable = False
                    break
                first, last = geom[0], geom[-1]
                if abs(float(first["lon"]) - float(last["lon"])) > 1e-10 or \
                   abs(float(first["lat"]) - float(last["lat"])) > 1e-10:
                    applicable = False
                    break
                rings.append([(float(p["lon"]), float(p["lat"])) for p in geom])
            if not applicable or len(rings) < 2:
                continue
            boxes = []
            for ring in rings:
                xs = [p[0] for p in ring]
                ys = [p[1] for p in ring]
                boxes.append((min(xs), max(xs), min(ys), max(ys)))
            disjoint = True
            for i in range(len(boxes)):
                for j in range(i + 1, len(boxes)):
                    ax0, ax1, ay0, ay1 = boxes[i]
                    bx0, bx1, by0, by1 = boxes[j]
                    if not (ax1 < bx0 or bx1 < ax0 or ay1 < by0 or by1 < ay0):
                        disjoint = False
                        break
                if not disjoint:
                    break
            if disjoint:
                expected += len(rings)
        if expected <= 0:
            return
        got = sum(1 for f in list(result or [])
                  if getattr(f, "geom", None) == "area"
                  and getattr(f, "source", "") == "osm_relation")
        violation = bool(got < expected)
        emit("R0001.CHECK", req=["REQ-0001"],
             detail={"expected": int(expected), "got": int(got)})
        if violation:
            emit("R0001.VIOLATION", req=["REQ-0001"],
                 detail={"expected": int(expected), "got": int(got)})
    except Exception:
        return


def prove_coverage(args, result):
    try:
        coords = args.get("coords")
        site_xy = args.get("site_xy")
        crs = args.get("crs")
        radius = args.get("radius_m")
        if not coords or len(coords) < 2 or site_xy is None or crs is None or radius is None:
            return
        crs_str = crs if isinstance(crs, str) else f"EPSG:{int(crs)}"
        tr = _transformer("EPSG:4326", crs_str)
        xs, ys = tr.transform([float(c[0]) for c in coords], [float(c[1]) for c in coords])
        pts = np.column_stack([np.asarray(xs, float), np.asarray(ys, float)])
        pts -= np.asarray(site_xy, float)
        r2 = float(radius) ** 2
        exact = 0.0
        for a, b in zip(pts[:-1], pts[1:]):
            d = b - a
            A = float(np.dot(d, d))
            if A <= 1e-18:
                continue
            B = 2.0 * float(np.dot(a, d))
            C = float(np.dot(a, a)) - r2
            disc = B * B - 4.0 * A * C
            seg_len = math.sqrt(A)
            inside = 0.0
            if disc > 0.0:
                sq = math.sqrt(disc)
                t1 = (-B - sq) / (2.0 * A)
                t2 = (-B + sq) / (2.0 * A)
                lo = max(0.0, min(t1, t2))
                hi = min(1.0, max(t1, t2))
                if hi > lo:
                    inside = hi - lo
            exact += seg_len * inside
        got = float(result) if result is not None else float("nan")
        violation = not math.isfinite(got) or abs(got - exact) > 1.0
        detail = {
            "result_m": None if not math.isfinite(got) else round(got, 3),
            "exact_m": round(exact, 3),
            "delta_m": None if not math.isfinite(got) else round(abs(got - exact), 3),
        }
        emit("R0002.CHECK", req=["REQ-0002"], detail=detail)
        if violation:
            emit("R0002.VIOLATION", req=["REQ-0002"], detail=detail)
    except Exception:
        return


def prove_coast_distance(args, result):
    try:
        coast = args.get("coast") or []
        points = args.get("points") or []
        if len(coast) != 1 or len(coast[0]) > 4 or len(points) != 1:
            return
        line = [(float(lon), float(lat)) for lon, lat in coast[0]]
        if len(line) < 2:
            return
        plon, plat = float(points[0][0]), float(points[0][1])
        if abs(plat) > 80.0:
            return
        if any(abs(lon - plon) > 2.0 or abs(lat - plat) > 2.0 for lon, lat in line):
            return
        zone = int((plon + 180.0) // 6.0) + 1
        epsg = (32600 if plat >= 0 else 32700) + zone
        tr = _transformer("EPSG:4326", f"EPSG:{epsg}")
        px, py = tr.transform(plon, plat)
        cxs, cys = tr.transform([p[0] for p in line], [p[1] for p in line])
        cpts = [np.array([float(x), float(y)]) for x, y in zip(cxs, cys)]
        p = np.array([float(px), float(py)])
        exact = min(_point_segment_distance(p, cpts[i], cpts[i + 1])
                    for i in range(len(cpts) - 1))
        got = None if result is None else float(result)
        violation = got is None or abs(got - exact) > 25.0
        detail = {
            "result_m": None if got is None else round(got, 3),
            "exact_m": round(exact, 3),
            "delta_m": None if got is None else round(abs(got - exact), 3),
        }
        emit("R0003.CHECK", req=["REQ-0003"], detail=detail)
        if violation:
            emit("R0003.VIOLATION", req=["REQ-0003"], detail=detail)
    except Exception:
        return


def prove_crossings(args, result):
    try:
        pts = args.get("pts")
        radius = args.get("radius")
        if pts is None or radius is None:
            return
        arr = np.asarray(pts, dtype=float)
        if arr.ndim != 2 or len(arr) < 2:
            return
        expected = _circle_crossings_exact(arr, float(radius))
        got = len(result or [])
        violation = bool(expected > got)
        detail = {"expected": int(expected), "got": int(got)}
        emit("R0004.CHECK", req=["REQ-0004"], detail=detail)
        if violation:
            emit("R0004.VIOLATION", req=["REQ-0004"], detail=detail)
    except Exception:
        return


def prove_measure_water(args, result):
    try:
        metrics = list(result or [])
        checked = 0
        mismatches = 0
        for m in metrics:
            dem = getattr(m, "flow_dem_dir", None)
            osm = getattr(m, "flow_osm_dir", None)
            if not dem or not osm:
                continue
            checked += 1
            expected = bool(dem == osm)
            actual = getattr(m, "flow_agree", None)
            if actual is None or bool(actual) != expected:
                mismatches += 1
        if checked:
            detail = {"checked": int(checked), "mismatches": int(mismatches)}
            emit("R0005.CHECK", req=["REQ-0005"], detail=detail)
            if mismatches > 0:
                emit("R0005.VIOLATION", req=["REQ-0005"], detail=detail)

        counts: dict[str, int] = {}
        watercourse_kinds = {"river", "stream", "canal", "culvert"}
        for m in metrics:
            name = getattr(m, "name", None)
            if not name:
                continue
            if str(getattr(m, "geom", "line")) != "line":
                continue
            if str(getattr(m, "kind", "")) not in watercourse_kinds:
                continue
            key = str(name)
            counts[key] = counts.get(key, 0) + 1
        if counts:
            duplicates = sum(1 for value in counts.values() if value > 1)
            detail = {"named_keys": int(len(counts)), "duplicates": int(duplicates)}
            emit("R0010.CHECK", req=["REQ-0010"], detail=detail)
            if duplicates > 0:
                emit("R0010.VIOLATION", req=["REQ-0010"], detail=detail)

        seen_hidden = False
        hidden_bad = 0
        for m in metrics:
            share = getattr(m, "hidden_share", None)
            if share is None:
                continue
            seen_hidden = True
            if float(share) >= 0.8 and getattr(m, "visible", None) is not False:
                hidden_bad += 1
        if seen_hidden:
            detail = {"bad": int(hidden_bad)}
            emit("R0009.CHECK", req=["REQ-0009"], detail=detail)
            if hidden_bad > 0:
                emit("R0009.VIOLATION", req=["REQ-0009"], detail=detail)
    except Exception:
        return


def prove_measure_waterbody(args, result):
    try:
        pts_arg = args.get("pts")
        if pts_arg is None:
            return
        pts = np.asarray(pts_arg, dtype=float)
        holes = [np.asarray(h, dtype=float) for h in (args.get("hole_pts") or [])]
        if len(pts) > 20 or any(len(h) > 20 for h in holes):
            return
        if len(pts) < 4:
            return
        expected = _polyline_point_inside(0.0, 0.0, pts)
        if expected and any(_polyline_point_inside(0.0, 0.0, h) for h in holes):
            expected = False
        actual = getattr(result, "site_inside", None)
        if actual is None:
            return
        violation = bool(bool(actual) != expected)
        detail = {"expected": bool(expected), "actual": bool(actual)}
        emit("R0006.CHECK", req=["REQ-0006"], detail=detail)
        if violation:
            emit("R0006.VIOLATION", req=["REQ-0006"], detail=detail)
    except Exception:
        return


def prove_water_mouth(args, result):
    try:
        if not isinstance(result, dict):
            return
        capped = int(result.get("capped_sides") or 0)
        width_capped = bool(result.get("width_capped"))
        ci = result.get("closure_index")
        reason = result.get("closure_reason")
        confidence = result.get("closure_confidence")
        violation = False
        if capped >= 2 and (ci is not None or reason != "flat_valley"):
            violation = True
        if capped > 0 and confidence != "low":
            violation = True
        if width_capped != (capped > 0):
            violation = True
        if ci is not None:
            try:
                if float(ci) < 0.0 or float(ci) >= 1.0:
                    violation = True
            except Exception:
                violation = True
        detail = {
            "capped_sides": capped,
            "closure_index": ci,
            "closure_reason": reason,
            "closure_confidence": confidence,
        }
        emit("R0007.CHECK", req=["REQ-0007"], detail=detail)
        if violation:
            emit("R0007.VIOLATION", req=["REQ-0007"], detail=detail)
    except Exception:
        return


def prove_detect_loop(args, result):
    try:
        if not isinstance(result, dict):
            return
        ratio = float(result.get("ratio") or 0.0)
        turn = float(result.get("turn_deg") or 0.0)
        area_k = float(result.get("area_k") or 0.0)
        is_loop = bool(result.get("is_loop"))
        if is_loop:
            violation = ratio < 2.99 or turn < 179.0 or area_k < 0.049
        else:
            violation = ratio > 3.05 and turn > 181.0 and area_k > 0.055
        detail = {"ratio": ratio, "turn_deg": turn, "area_k": area_k, "is_loop": is_loop}
        emit("R0008.CHECK", req=["REQ-0008"], detail=detail)
        if violation:
            emit("R0008.VIOLATION", req=["REQ-0008"], detail=detail)
    except Exception:
        return


PROVE = {
    "geosite.water:parse_features": prove_parse_features,
    "geosite.water:_coverage_m": prove_coverage,
    "geosite.water:_coast_distance_m": prove_coast_distance,
    "geosite.water:_crossings_with_circle": prove_crossings,
    "geosite.water:measure_water": prove_measure_water,
    "geosite.water:_measure_waterbody": prove_measure_waterbody,
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:_detect_loop": prove_detect_loop,
}
>>>
<<<FILE test_scenario.py
from __future__ import annotations

import numpy as np


def test_relation_keeps_all_disjoint_outer_polygons():
    from geosite import water

    members = []
    for i in range(10):
        cx = -0.1 + (i % 5) * 0.002
        cy = 51.5 + (i // 5) * 0.002
        dx, dy = 0.0004, 0.0003
        ring = [
            (cx - dx, cy - dy),
            (cx + dx, cy - dy),
            (cx + dx, cy + dy),
            (cx - dx, cy + dy),
            (cx - dx, cy - dy),
        ]
        members.append({
            "type": "way",
            "ref": 100 + i,
            "role": "outer",
            "geometry": [{"lon": x, "lat": y} for x, y in ring],
        })
    payload = {
        "elements": [{
            "type": "relation",
            "id": 999,
            "tags": {"natural": "water"},
            "members": members,
        }]
    }
    water.parse_features(payload, lat=51.5, lon=-0.1, radius_m=8000)


def test_channel_length_inside_circle_is_not_midpoint_estimate():
    from pyproj import Transformer

    from geosite import water

    fwd = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    inv = Transformer.from_crs("EPSG:32630", "EPSG:4326", always_xy=True)
    x0, y0 = fwd.transform(-0.0984, 51.5138)
    site_xy = np.array([x0, y0])
    coords = []
    for dx, dy in [(-100.0, 0.0), (5000.0, 0.0)]:
        lon, lat = inv.transform(x0 + dx, y0 + dy)
        coords.append((lon, lat))
    water._coverage_m(coords, site_xy, 32630, 2000.0)


def test_coast_distance_is_measured_to_segment():
    from geosite import water

    coast = [[(-0.12, 51.5000), (-0.08, 51.5000)]]
    points = [(-0.1, 51.5005)]
    water._coast_distance_m(coast, points)


def test_circle_crossing_with_both_endpoints_outside():
    from geosite import water

    pts = np.array([[-3000.0, 0.0], [3000.0, 0.0]], dtype=float)
    water._crossings_with_circle(pts, 2000.0)


def test_flow_agree_is_not_replaced_by_global_way_share():
    from affine import Affine
    from pyproj import Transformer

    from geosite import water
    from geosite.dem import DemGrid

    fwd = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    inv = Transformer.from_crs("EPSG:32630", "EPSG:4326", always_xy=True)
    sx, sy = fwd.transform(-0.0984, 51.5138)
    site_xy = np.array([sx, sy])

    n, res = 241, 50.0
    origin_x = sx - 6000.0
    origin_y = sy + 6000.0
    cols = np.arange(n, dtype="float32") * res + res / 2.0
    row = (100.0 + cols * 0.01).astype("float32")
    data = np.tile(row, (n, 1))
    grid = DemGrid(data, Affine(res, 0.0, origin_x, 0.0, -res, origin_y),
                   "EPSG:32630", res)

    def geometry(points):
        out = []
        for dx, dy in points:
            lon, lat = inv.transform(sx + dx, sy + dy)
            out.append({"lon": lon, "lat": lat})
        return out

    downhill_x = [1500.0, 1000.0, 500.0, 0.0, -500.0, -1000.0, -1500.0]
    uphill_x = list(reversed(downhill_x))
    ways = [
        (1, "Test Down A", [(x, 600.0) for x in downhill_x]),
        (2, "Test Down B", [(x, -1000.0) for x in downhill_x]),
        (3, "Test Up C", [(x, 1500.0) for x in uphill_x]),
    ]
    elements = []
    for osm_id, name, pts in ways:
        elements.append({
            "type": "way",
            "id": osm_id,
            "tags": {"name": name, "waterway": "river"},
            "geometry": geometry(pts),
        })
    payload = {"elements": elements}

    water.measure_water(51.5138, -0.0984, crs=32630, grid=grid, site_xy=site_xy,
                        radius_m=8000, allow_network=False, payload=payload)


def test_site_inside_waterbody_excludes_island_hole():
    from geosite import water

    outer = np.array([
        [-100.0, -100.0],
        [100.0, -100.0],
        [100.0, 100.0],
        [-100.0, 100.0],
        [-100.0, -100.0],
    ])
    hole = np.array([
        [-20.0, -20.0],
        [20.0, -20.0],
        [20.0, 20.0],
        [-20.0, 20.0],
        [-20.0, -20.0],
    ])
    feature = water.Feature(
        17, "way", "Pond", "lake", {}, [], True, "area",
        names=["Pond"], source="osm_way",
    )
    water._measure_waterbody(
        feature, pts=outer, nearest_seg=0, nearest_m=100.0,
        hole_pts=[hole], offset_deg=0.0,
    )
>>>
<<<FILE bugs.json
{
  "REQ-0001#C1": "В _assemble_relation стоит limit=8: после восьмого полигона функция возвращает результат, поэтому остальные части мультиполигона отношения OSM молча отбрасываются. Это противоречит сборке отношения целиком (например, у отношения Темзы с десятками колец).",
  "REQ-0002#C1": "_coverage_m проверяет только середину каждого отрезка: если середина вне круга, весь отрезок считается снаружи, даже если большая его часть лежит внутри круга; если середина внутри, прибавляется вся длина отрезка, включая часть снаружи. Это не длина русла внутри круга 2 км.",
  "REQ-0003#C1": "_coast_distance_m измеряет расстояние только до прореженных вершин береговой линии (line[::len//40]), а не до сегментов ломаной. При длинном прямом участке берега ближайшая точка между вершинами не находится, и расстояние может быть многократно завышено.",
  "REQ-0004#C1": "_crossings_with_circle пропускает отрезок, если оба его конца лежат по одну сторону по расстоянию от центра (условие (da-radius)*(db-radius)>0). Для хорды, у которой оба конца снаружи, но сам отрезок пересекает круг, возвращается ноль пересечений вместо двух.",
  "REQ-0005#C1": "measure_water после measure_feature перезаписывает flow_agree значением (flow_convention_share(features) >= 0.6). Это общая доля согласных кусков по выборке, а не сравнение flow_dem_dir и flow_osm_dir у конкретного водотока; у реки с расхождением рельефа и OSM поле может стать true из-за большинства других кусков.",
  "REQ-0006#C1": "_measure_waterbody вычисляет site_inside только по _point_in_poly(0, 0, pts) для внешнего кольца и не проверяет hole_pts. Если участок лежит на острове внутри озера, возвращается site_inside=true, хотя дыра — суша."
}
>>>

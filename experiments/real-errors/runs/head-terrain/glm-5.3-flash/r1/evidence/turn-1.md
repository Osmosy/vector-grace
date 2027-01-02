<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 28359, "completion_tokens": 11387, "total_tokens": 39746, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00994735, "allowance": 0.00994735, "tokens": {"input": 28359, "output": 11387, "reasoning": 4096, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "24 горы — сектора по 15°, гора 子 центрирована на севере (352.5°…7.5°); пик в данном истинном азимуте попадает в свою гору",
    "source": "README.md, раздел «Что именно считается» → 24 горы",
    "claims": [
      {
        "id": "C1",
        "text": "самая высокая точка сетки учтена в той горе, которой принадлежит её истинный азимут, в кольце, куда попадает её расстояние",
        "expect": [
          {"match": {"event": "MOUNTAIN.ASSIGN", "detail.ok": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "По каждой горе и кольцу пишутся: максимум и среднее превышение над точкой, угол горизонта и азимут самого высокого луча, доля возвышенностей (порог 5 м превышения); кольца 0–0.5 / 0.5–2 / 2–8 / 8–50 км",
    "source": "README.md «24 горы — … кольца 0–0.5 / 0.5–2 / 2–8 / 8–50 км: максимум и среднее превышение над точкой, угол горизонта, доля возвышенностей, азимут самого высокого луча»",
    "claims": [
      {
        "id": "C1",
        "text": "max_rel_elev_m, mean_rel_elev_m, horizon_deg, horizon_azimuth, hill_share в кольце с данными совпадают с независимым пересчётом по маске сектора и кольца",
        "expect": [
          {"match": {"event": "MOUNTAIN.RING", "detail.metrics_ok": true}, "min": 5},
          {"match": {"event": "MOUNTAIN.RING", "detail.ring_ok": true}, "min": 5}
        ]
      },
      {
        "id": "C2",
        "text": "hill_share считается по превышению строго больше 5 м (HILL_THRESHOLD_M), а не по любому положительному превышению",
        "expect": [
          {"match": {"event": "MOUNTAIN.RING", "detail.hillshare_ok": true}, "min": 5}
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "Азимуты в полярной рамке — истинные: сеточный север UTM повёрнут к центральному меридиану, поправка на сходимость меридианов обязательна (у Лондона ~2.27°)",
    "source": "README.md «Ловушки, уже учтённые → Азимуты истинные»; docs/calc/geometry.md; docstring polar_frame",
    "claims": [
      {
        "id": "C1",
        "text": "для UTM-сетки bearing пикселя, лежащего строго к северу по геодезии, равен 0° с точностью лучше 0.1°",
        "expect": [
          {"match": {"event": "POLAR.NORTH", "detail.grid_utm": true, "detail.err_deg": {"lt": 0.1}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "Четыре духа считаются от оси участка, а не от сторон света: back — фасад+180°, front — фасад, left — фасад−90°, right — фасад+90°; в пакете нейтральные имена back/front/left/right",
    "source": "README.md «Четыре духа — от оси участка, а не от сторон света»; H4 в коде и тестах",
    "claims": [
      {
        "id": "C1",
        "text": "превышение и расстояние каждого духа совпадают с независимым пересчётом по сектору ±45° вокруг соответствующего азимута оси",
        "expect": [
          {"match": {"event": "SPIRITS.AXIS", "detail.back_ok": true, "detail.front_ok": true, "detail.left_ok": true, "detail.right_ok": true}, "min": 2}
        ]
      },
      {
        "id": "C2",
        "text": "left_vs_right равно разности превышений left − right",
        "expect": [
          {"match": {"event": "SPIRITS.AXIS", "detail.lvr_ok": true}, "min": 2}
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "Драконья жила — восхождение по градиенту от точки до локального максимума: длина считается по фактическим шагам пути, перепад — высота пика минус высота точки",
    "source": "README.md «Драконья жила — восхождение по градиенту от точки до локального максимума: длина, перепад, число изгибов…»",
    "claims": [
      {
        "id": "C1",
        "text": "length_km равна сумме длин фактических шагов пути (пересчёт по координатам пути), drop_m равна высоте последней точки пути минус z0",
        "expect": [
          {"match": {"event": "VEIN.PATH", "detail.len_ok": true, "detail.drop_ok": true}, "min": 3}
        ]
      },
      {
        "id": "C2",
        "text": "каждый шаг пути не ведёт вниз больше чем на 1 м (восхождение, плоские шаги допустимы)",
        "expect": [
          {"match": {"event": "VEIN.PATH", "detail.monotonic_ok": true}, "min": 3}
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "E-031: если высота точки не измерена (пустота DEM в самой точке), относительные высоты и драконья жила не считаются: dragon_vein = null, четыре духа не пишутся, причина — в terrain_notes; нуль вместо «не измерено» запрещён",
    "source": "docs/calc/invariants.md и комментарий E-031 в measure_site; README «Защита от неверных расчётов»",
    "claims": [
      {
        "id": "C1",
        "text": "на сетке с пустотой (NaN) в точке участка elev_m = null, dragon_vein = null, four_spirits отсутствует, в terrain_notes есть причина",
        "expect": [
          {"match": {"event": "SITE.VOID", "detail.elev_none": true, "detail.vein_none": true, "detail.no_spirits": true, "detail.note_ok": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0007": {
    "text": "Точка: уклон, экспозиция, форма (гребень / низина / склон / плоско-уступ) и превышение над окрестностью в радиусе 200 м; уклон и экспозиция на плоскости с уклоном 0.2 к югу дают аспект 180°",
    "source": "README.md «Точка — уклон, экспозиция, форма…, превышение над окрестностью в радиусе 200 м»; test_slope_and_aspect_on_plane_falling_south",
    "claims": [
      {
        "id": "C1",
        "text": "на синтетическом склоне к югу aspect_deg ≈ 180°, slope_deg ≈ atan(0.2), lift_over_200m_m присутствует и форма из допустимого набора",
        "expect": [
          {"match": {"event": "POINT.DONE", "detail.aspect_ok": true, "detail.slope_ok": true, "detail.shape_ok": true, "detail.lift_present": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0008": {
    "text": "Пустоты (море, дыры съёмки) не интерполируются и не читаются как «плоско»: в кольце с пустотой пишется void_share, а высоты — null с причиной",
    "source": "README.md и комментарий G4.4/S5 в mountain_sectors; test_voids_are_counted_and_do_not_become_zero",
    "claims": [
      {
        "id": "C1",
        "text": "кольцо, целиком состоящее из пустоты, даёт max/mean/horizon = null и reason «кольцо без измерений», а не нули",
        "expect": [
          {"match": {"event": "MOUNTAIN.RING", "detail.void_ring": true, "detail.nulls_ok": true}, "min": 1},
          {"match": {"event": "MOUNTAIN.RING", "detail.void_ring": true, "detail.zero_as_measurement": false}, "min": 1}
        ]
      }
    ]
  }
}
>>>

<<<FILE provers.py
"""Профверы: снимают записи лога с готовых ответов функций geosite.

Каждая проверка пересчитывает обещанную величину самостоятельным путём
(свои маски, своя геодезия через pyproj), не опираясь на внутренние помощники
проверяемого кода там, где это возможно.
"""

from __future__ import annotations

import math

import numpy as np

from probe import emit

MOUNTAIN_NAMES = None  # лениво возьмём из geosite.geo


def _mountains():
    global MOUNTAIN_NAMES
    if MOUNTAIN_NAMES is None:
        from geosite import geo
        MOUNTAIN_NAMES = list(geo.MOUNTAINS)
    return MOUNTAIN_NAMES


def _sector_mask(bearing, lo, hi):
    lo, hi = lo % 360.0, hi % 360.0
    if lo <= hi:
        return (bearing >= lo) & (bearing < hi)
    return (bearing >= lo) | (bearing < hi)


def _ring_values(frame, rel, lo, hi, r0_m, r1_m):
    band = _sector_mask(frame.bearing, lo, hi) & (frame.dist >= r0_m) & (frame.dist < r1_m)
    mask = band & frame.valid & np.isfinite(rel)
    return frame.dist[mask], rel[mask], frame.bearing[mask], bool(mask.any())


def prove_polar_frame(args, result):
    """REQ-0003: bearing пикселя строго к северу по геодезии должен быть 0°."""
    grid, x0, y0, frame = args["grid"], args["x0"], args["y0"], result
    crs = getattr(grid, "crs", None)
    crs_str = str(crs) if crs is not None else ""
    is_utm = "326" in crs_str or "327" in crs_str or "UTM" in crs_str.upper()
    if not is_utm:
        emit("POLAR.NORTH", req=["REQ-0003"],
             detail={"grid_utm": False, "err_deg": None, "skipped": True})
        return
    try:
        from pyproj import CRS, Transformer
        src = CRS.from_user_input(crs)
        tr = Transformer.from_crs(src, CRS.from_epsg(4326), always_xy=True)
        # пиксель на ~2 км к северу в координатах сетки
        step = 2000.0
        px, py = x0, y0 + step
        lon0, lat0 = tr.transform(x0, y0)
        lon1, lat1 = tr.transform(px, py)
        geodesic_az = None
        try:
            from geosite import geo as g
            geodesic_az = g.azimuth_geodesic(lat0, lon0, lat1, lon1)
        except Exception:
            geodesic_az = None
        if geodesic_az is None:
            emit("POLAR.NORTH", req=["REQ-0003"],
                 detail={"grid_utm": True, "err_deg": None, "geodesic_failed": True})
            return
        # bearing того же пикселя из готовой рамки
        h, w = grid.data.shape
        cols = np.arange(w)
        xs = grid.transform.c + (cols + 0.5) * grid.transform.a
        col = int(np.argmin(np.abs(xs - px)))
        rows = np.arange(h)
        ys = grid.transform.f + (rows + 0.5) * grid.transform.e
        row = int(np.argmin(np.abs(ys - py)))
        idx = row * w + col
        bearing = float(np.asarray(frame.bearing).reshape(-1)[idx])
        dist = float(np.asarray(frame.dist).reshape(-1)[idx])
        err = abs((bearing - geodesic_az + 180.0) % 360.0 - 180.0)
        emit("POLAR.NORTH", req=["REQ-0003"],
             detail={"grid_utm": True, "err_deg": round(err, 4),
                     "bearing": round(bearing, 3), "geodesic_az": round(geodesic_az, 3),
                     "dist_m": round(dist, 1)})
    except Exception as exc:
        emit("POLAR.NORTH", req=["REQ-0003"],
             detail={"grid_utm": True, "err_deg": None, "error": str(exc)})


def prove_mountain_sectors(args, result):
    """REQ-0001, REQ-0002, REQ-0008: независимый пересчёт колец и привязка пика."""
    grid, frame, z0 = args["grid"], args["frame"], args["z0"]
    names = _mountains()
    rel = np.asarray(grid.data) - z0
    rings_km = [(0.0, 0.5), (0.5, 2.0), (2.0, 8.0), (8.0, 50.0)]
    # REQ-0001: глобальный пик и его гора
    finite = np.isfinite(rel) & np.asarray(result and True)
    arr = np.asarray(grid.data)
    if np.isfinite(arr).any():
        flat = np.where(np.isfinite(rel), rel, -np.inf)
        imax = int(np.argmax(flat))
        h, w = arr.shape
        row, col = divmod(imax, w)
        peak_rel = float(rel[row, col])
        peak_brg = float(np.asarray(frame.bearing)[row, col])
        peak_dist = float(np.asarray(frame.dist)[row, col])
        idx_m = int(round((peak_brg % 360.0) / 15.0)) % 24
        expected_name = names[idx_m]
        ok = False
        for sec in result:
            if sec.name != expected_name:
                continue
            for r_out, (r0, r1) in zip(sec.rings, rings_km):
                if r0 * 1000 <= peak_dist < r1 * 1000:
                    got = r_out.get("max_rel_elev_m")
                    ok = got is not None and abs(got - peak_rel) <= 0.15
        emit("MOUNTAIN.ASSIGN", req=["REQ-0001"],
             detail={"ok": bool(ok), "peak_bearing": round(peak_brg, 2),
                     "expected_mountain": expected_name,
                     "peak_rel": round(peak_rel, 2)})
    # REQ-0002 / REQ-0008: пересчёт метрик колец
    half = 7.5
    for sec in result:
        mi = names.index(sec.name)
        center = mi * 15.0
        for r_out, (r0, r1) in zip(sec.rings, rings_km):
            dists, vals, brgs, any_meas = _ring_values(
                frame, rel, center - half, center + half, r0 * 1000.0, r1 * 1000.0)
            void_ring = (not any_meas)
            band_any = _sector_mask(np.asarray(frame.bearing), center - half, center + half) & \
                       (np.asarray(frame.dist) >= r0 * 1000.0) & (np.asarray(frame.dist) < r1 * 1000.0)
            void_share = float(np.mean(~np.asarray(frame.valid)[band_any])) if band_any.any() else None
            if void_ring:
                nulls_ok = (r_out.get("max_rel_elev_m") is None and
                            r_out.get("mean_rel_elev_m") is None and
                            r_out.get("horizon_deg") is None and
                            r_out.get("hill_share") is None)
                zero_as_measurement = (r_out.get("max_rel_elev_m") == 0.0 and void_share and void_share > 0.99)
                emit("MOUNTAIN.RING", req=["REQ-0008"],
                     detail={"void_ring": True, "nulls_ok": bool(nulls_ok),
                             "zero_as_measurement": bool(zero_as_measurement),
                             "void_share": void_share,
                             "reason": r_out.get("reason")})
                continue
            # независимые метрики
            angles = np.degrees(np.arctan2(vals - 2.0, np.maximum(dists, 1.0)))
            im = int(np.argmax(angles))
            exp_max = float(np.max(vals))
            exp_mean = float(np.mean(vals))
            exp_horizon = float(angles[im])
            exp_az = float(brgs[im])
            exp_hill = float(np.mean(vals > 5.0))
            got_max = r_out.get("max_rel_elev_m")
            got_mean = r_out.get("mean_rel_elev_m")
            got_hz = r_out.get("horizon_deg")
            got_az = r_out.get("horizon_azimuth")
            got_hill = r_out.get("hill_share")
            metrics_ok = (got_max is not None and abs(got_max - exp_max) <= 0.15 and
                          got_mean is not None and abs(got_mean - exp_mean) <= 0.15 and
                          got_hz is not None and abs(got_hz - exp_horizon) <= 0.05 and
                          got_az is not None and abs((got_az - exp_az + 180) % 360 - 180) <= 0.2)
            hillshare_ok = got_hill is not None and abs(got_hill - exp_hill) <= 0.01
            # проверка порога: hill_share должна отличаться от доли vals>0, если такие есть
            positive = float(np.mean(vals > 0.0))
            threshold_distinguishable = (positive < 0.999) or (exp_hill >= 0.999)
            ring_ok = (r_out.get("r_km") == [r0, r1])
            emit("MOUNTAIN.RING", req=["REQ-0002"],
                 detail={"metrics_ok": bool(metrics_ok), "hillshare_ok": bool(hillshare_ok and threshold_distinguishable),
                         "ring_ok": bool(ring_ok), "void_ring": False,
                         "mountain": sec.name, "r_km": [r0, r1],
                         "exp_max": round(exp_max, 2), "got_max": got_max,
                         "exp_hill": round(exp_hill, 3), "got_hill": got_hill,
                         "positive_share": round(positive, 3)})


def prove_four_spirits(args, result):
    """REQ-0004: духи от оси; независимый пересчёт по секторам ±45°."""
    grid, frame, z0, facing = args["grid"], args["frame"], args["z0"], args["facing_deg"]
    meso_km = args.get("meso_km", 8.0)
    rel = np.asarray(grid.data) - z0
    dists = np.asarray(frame.dist)
    brgs = np.asarray(frame.bearing)
    valid = np.asarray(frame.valid) & np.isfinite(rel)

    def sector_peak(center):
        mask = _sector_mask(brgs, center - 45.0, center + 45.0) & \
               (dists <= meso_km * 1000.0) & (dists >= 1000.0) & valid
        if not mask.any():
            return None, None
        vals = rel[mask]
        d = dists[mask]
        im = int(np.argmax(vals))
        return float(vals[im]), float(d[im] / 1000.0)

    back_c = (facing + 180.0) % 360.0
    front_c = facing % 360.0
    left_c = (facing - 90.0) % 360.0
    right_c = (facing + 90.0) % 360.0

    def cmp(spirit, center):
        exp_rel, exp_dist = sector_peak(center)
        got = result.get(spirit) or {}
        if exp_rel is None:
            return got.get("rel_elev_m") in (None, 0.0)
        gr, gd = got.get("rel_elev_m"), got.get("dist_km")
        return (gr is not None and abs(gr - exp_rel) <= 0.15 and
                gd is not None and abs(gd - exp_dist) <= 0.05)

    back_ok = cmp("back", back_c)
    front_ok = cmp("front", front_c)
    left_ok = cmp("left", left_c)
    right_ok = cmp("right", right_c)
    lr = result.get("left") or {}
    rr = result.get("right") or {}
    lvr = result.get("left_vs_right")
    lvr_ok = lvr is not None and abs(lvr - round((lr.get("rel_elev_m") or 0.0) - (rr.get("rel_elev_m") or 0.0), 1)) <= 0.11
    emit("SPIRITS.AXIS", req=["REQ-0004"],
         detail={"back_ok": bool(back_ok), "front_ok": bool(front_ok),
                 "left_ok": bool(left_ok), "right_ok": bool(right_ok),
                 "lvr_ok": bool(lvr_ok), "facing": facing,
                 "neutral_names": set(result) >= {"back", "front", "left", "right", "left_vs_right"}})


def prove_dragon_vein(args, result):
    """REQ-0005: длина по фактическим шагам, перепад = пик − z0, путь не падает."""
    grid, x0, y0, z0 = args["grid"], args["x0"], args["y0"], args["z0"]
    path = result.path
    lens = 0.0
    monotonic = True
    prev_z = z0
    for (xa, ya), (xb, yb) in zip(path[:-1], path[1:]):
        step = math.hypot(xb - xa, yb - ya)
        lens += step
        zb = grid.point_value(xb, yb)
        if not math.isnan(zb) and zb < prev_z - 1.0:
            monotonic = False
        if not math.isnan(zb):
            prev_z = zb
    len_ok = abs(result.length_km - lens / 1000.0) <= 0.02
    peak_z = grid.point_value(*path[-1])
    if math.isnan(peak_z):
        drop_ok = result.drop_m == 0.0
    else:
        drop_ok = abs(result.drop_m - (peak_z - z0)) <= 0.2
    emit("VEIN.PATH", req=["REQ-0005"],
         detail={"len_ok": bool(len_ok), "drop_ok": bool(drop_ok),
                 "monotonic_ok": bool(monotonic),
                 "length_km": result.length_km, "recomputed_km": round(lens / 1000.0, 3),
                 "drop_m": result.drop_m, "n_points": len(path)})


def prove_measure_site(args, result):
    """REQ-0006 (E-031): пустота DEM в точке — жила null, духов нет, причина записана."""
    elev = result.get("elev_m")
    void = elev is None
    vein = result.get("dragon_vein")
    spirits = result.get("four_spirits")
    notes = result.get("terrain_notes") or []
    note_ok = any("не измерена" in n or "пустот" in n for n in notes)
    vein_none = vein is None
    no_spirits = spirits is None
    # нуль вместо «не измерено» запрещён: жила с нулевой длиной при void — подделка
    fake_zero = (not vein_none) and void
    emit("SITE.VOID", req=["REQ-0006"],
         detail={"elev_none": bool(void), "vein_none": bool(vein_none),
                 "no_spirits": bool(no_spirits), "note_ok": bool(note_ok),
                 "fake_zero_vein": bool(fake_zero),
                 "notes": notes[:3]})


def prove_point_description(args, result):
    """REQ-0007: уклон/экспозиция/форма/превышение — смысловая сверка."""
    slope = result.get("slope_deg")
    aspect = result.get("aspect_deg")
    shape = result.get("shape")
    lift = result.get("lift_over_200m_m")
    aspect_ok = aspect is not None and abs(((aspect - 180.0) + 180) % 360 - 180) <= 2.0
    slope_ok = slope is not None and abs(slope - math.degrees(math.atan(0.2))) <= 1.0
    shape_ok = shape in {"склон", "гребень", "низина", "плоско / уступ"}
    emit("POINT.DONE", req=["REQ-0007"],
         detail={"aspect_ok": bool(aspect_ok), "slope_ok": bool(slope_ok),
                 "shape_ok": bool(shape_ok), "lift_present": lift is not None,
                 "slope_deg": slope, "aspect_deg": aspect, "shape": shape})


PROVE = {
    "geosite.terrain.polar_frame": prove_polar_frame,
    "geosite.terrain.mountain_sectors": prove_mountain_sectors,
    "geosite.terrain.four_spirits": prove_four_spirits,
    "geosite.terrain.dragon_vein": prove_dragon_vein,
    "geosite.terrain.measure_site": prove_measure_site,
    "geosite.terrain.point_description": prove_point_description,
}
>>>

<<<FILE test_scenario.py
"""Сценарные входы: только вызывают код, без assert.

REQ-0006: сетка с пустотой (NaN) в точке участка — проверка E-031 через measure_site
с DEM-файлом, собранным на месте.
"""

from __future__ import annotations

import numpy as np
import pytest

from geosite import terrain
from geosite.dem import DemGrid

affine = pytest.importorskip("affine")


def _write_void_tif(tmp_path, n=121, res=90.0):
    """DEM 90 м: всё измерено, кроме центра (круг пустоты ~300 м вокруг точки)."""
    import rasterio
    from rasterio.transform import Affine

    data = np.full((n, n), 50.0, dtype="float32")
    c = n // 2
    yy, xx = np.mgrid[0:n, 0:n]
    void = (np.abs(xx - c) <= 2) & (np.abs(yy - c) <= 2)
    data[void] = np.nan
    transform = Affine(res, 0, 0, 0, -res, n * res)
    path = tmp_path / "void_dem.tif"
    with rasterio.open(path, "w", driver="GTiff", height=n, width=n, count=1,
                       dtype="float32", crs="EPSG:32630", transform=transform,
                       nodata=np.nan) as dst:
        dst.write(data, 1)
    return path


def test_measure_site_on_dem_void(tmp_path):
    """Точка в пустоте DEM: жила и духи не должны подменять «не измерено» нулём."""
    path = _write_void_tif(tmp_path)
    # точка в центре сетки EPSG:32630 (0, 5_000_000+n*res/2 не нужен — берём центр transform)
    x0 = 0.0 + (121 / 2) * 90.0
    y0 = 121 * 90.0 - (121 / 2) * 90.0
    lon, lat = 0.0, 0.0
    # координаты (0,0) в EPSG:32630 — вне этой сетки; вместо пересчёта передаём lat/lon,
    # соответствующие центру сетки: EPSG:32630, x=x0, y=y0
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:32630", "EPSG:4326", always_xy=True)
    lon, lat = tr.transform(x0, y0)
    terrain.measure_site(lat, lon, crs=32630, resolution_m=90.0, macro_km=5.0,
                         facing_deg=180.0, dem_path=path, with_landforms=False)


def test_measure_site_on_south_slope(tmp_path):
    """REQ-0007: плоский склон к югу — уклон, экспозиция, форма, превышение."""
    import rasterio
    from rasterio.transform import Affine as RAffine

    n, res = 121, 90.0
    yy, xx = np.mgrid[0:n, 0:n]
    ys = n * res - (yy + 0.5) * res
    data = (300.0 + 0.2 * ys).astype("float32")
    transform = RAffine(res, 0, 0, 0, -res, n * res)
    path = tmp_path / "slope_dem.tif"
    with rasterio.open(path, "w", driver="GTiff", height=n, width=n, count=1,
                       dtype="float32", crs="EPSG:32630", transform=transform) as dst:
        dst.write(data, 1)
    x0 = (n / 2) * res
    y0 = (n / 2) * res
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:32630", "EPSG:4326", always_xy=True)
    lon, lat = tr.transform(x0, y0)
    terrain.measure_site(lat, lon, crs=32630, resolution_m=90.0, macro_km=5.0,
                         facing_deg=180.0, dem_path=path, with_landforms=False)
>>>

<<<FILE bugs.json
{
  "REQ-0006#C1": "E-031 не работает для пустоты DEM в точке: z0 из point_value — это NaN, а не None, поэтому ветка «if z0 is None» в measure_site мертва для этого случая. При NaN в точке (и в мезо-слое) elev_m честно становится null, но dragon_vein всё равно считается (возвращает length_km=0.0/drop_m=0.0 — «живой» нуль вместо «не измерено», fake_zero_vein=true), а four_spirits при заданном фасаде пишется с rel_elev_m=NaN. Обещанное «четыре духа и жила не считаются, причина в terrain_notes» выполняется только для точки вне сетки (z0=None), но не для обещанного случая «пустота DEM в самой точке»."
}
>>>

Заметки по формату expect в claims.json: условия `{"match": {...}, "min": N}` требуют N записей с совпадающими полями; `detail.имя` — путь в detail. В provers.py все булевы детали записываются явно, чтобы условия были проверяемы. Если `none`-условия понадобятся — формат поддержан, но здесь все отрицательные факты выражены булевыми полями внутри совпавших записей (надёжнее при глобальном логе).

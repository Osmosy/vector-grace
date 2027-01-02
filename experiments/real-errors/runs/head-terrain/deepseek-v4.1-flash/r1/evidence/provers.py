from __future__ import annotations

import math

import numpy as np
from probe import emit


def _finite(x):
    try:
        return x is not None and math.isfinite(float(x))
    except Exception:
        return False


def _adiff(a, b):
    return abs((float(a) - float(b) + 180.0) % 360.0 - 180.0)


def prove_polar(args, result):
    try:
        grid = args.get("grid")
        x0 = args.get("x0")
        y0 = args.get("y0")
        if grid is None or x0 is None or y0 is None:
            return
        tr = grid.transform
        h, w = grid.data.shape
        res_m = float(getattr(grid, "resolution_m", 0.0) or 0.0)
        small_grid = bool(res_m > 0 and max(h, w) * res_m <= 5000.0)
        off = args.get("offset_deg", None)
        explicit = off is not None

        r, c = 0, 0
        xs = tr.c + (c + 0.5) * tr.a
        ys = tr.f + (r + 0.5) * tr.e
        dx, dy = xs - x0, ys - y0

        detail = {
            "explicit_offset": bool(explicit),
            "small_grid": small_grid,
            "valid_shape_ok": bool(getattr(result, "valid").shape == grid.data.shape),
        }

        if explicit:
            expected_b = (math.degrees(math.atan2(dx, dy)) + float(off)) % 360.0
            got_b = float(result.bearing[r, c])
            expected_d = math.hypot(dx, dy)
            got_d = float(result.dist[r, c])
            detail["offset_deg"] = float(off)
            detail["bearing_ok"] = bool(_adiff(got_b, expected_b) <= 0.05)
            detail["dist_ok"] = bool(abs(got_d - expected_d) <= max(1e-3, 1e-6 * expected_d))
        elif small_grid and getattr(grid, "crs", None) is not None:
            # Независимая проверка истинного азимута через геодезию WGS84.
            ok = None
            try:
                from pyproj import Geod, Transformer

                to_geo = Transformer.from_crs(grid.crs, "EPSG:4326", always_xy=True)
                lon0, lat0 = to_geo.transform(x0, y0)
                lon1, lat1 = to_geo.transform(xs, ys)
                az12, _, geod_dist = Geod(ellps="WGS84").inv(lon0, lat0, lon1, lat1)
                if geod_dist and geod_dist > 1.0:
                    got_b = float(result.bearing[r, c])
                    ok = bool(_adiff(got_b, az12) <= 0.25)
            except Exception:
                ok = None
            if ok is not None:
                detail["default_true_az_ok"] = ok

        emit("TERRAIN.POLAR", req=["REQ-0001"], detail=detail)
    except Exception:
        return


def prove_sector_slice(args, result):
    try:
        bearing = args.get("bearing")
        lo = args.get("lo")
        hi = args.get("hi")
        if bearing is None or lo is None or hi is None:
            return
        arr = np.asarray(bearing, dtype=float)
        if arr.size > 10:
            return
        lo_n = float(lo) % 360.0
        hi_n = float(hi) % 360.0
        if lo_n <= hi_n:
            expected = (arr >= lo_n) & (arr < hi_n)
        else:
            expected = (arr >= lo_n) | (arr < hi_n)
        got = np.asarray(result, dtype=bool)
        emit(
            "TERRAIN.SLICE",
            req=["REQ-0002"],
            detail={
                "n": int(arr.size),
                "lo": lo_n,
                "hi": hi_n,
                "has_wrap": bool(lo_n > hi_n),
                "all_ok": bool(got.shape == expected.shape and np.array_equal(got, expected)),
            },
        )
    except Exception:
        return


def prove_mountain_sectors(args, result):
    try:
        from geosite import geo as geo_mod

        sectors = list(result)
        rings_arg = args.get("rings")
        if rings_arg is None:
            expected_rings = [(0.0, 0.5), (0.5, 2.0), (2.0, 8.0), (8.0, 50.0)]
        else:
            expected_rings = list(rings_arg)
        n_expected = len(expected_rings)

        dims_ok = len(sectors) == 24
        names = [getattr(s, "name", None) for s in sectors]
        try:
            names_ok = names == list(geo_mod.MOUNTAINS)
        except Exception:
            names_ok = len(names) == 24 and all(isinstance(n, str) for n in names)

        metrics_sane = True
        horizon_ok = True
        full_void_count = 0
        void_null_ok = True

        for idx, sector in enumerate(sectors):
            rings = list(getattr(sector, "rings", []))
            if len(rings) != n_expected:
                dims_ok = False
            center = idx * 15.0
            for ring in rings:
                mx = ring.get("max_rel_elev_m")
                mn = ring.get("mean_rel_elev_m")
                hz = ring.get("horizon_deg")
                az = ring.get("horizon_azimuth")
                hs = ring.get("hill_share")
                vs = ring.get("void_share")

                if vs is not None and abs(float(vs) - 1.0) < 1e-9:
                    full_void_count += 1
                    if (
                        mx is not None
                        or mn is not None
                        or hz is not None
                        or az is not None
                        or hs is not None
                    ):
                        void_null_ok = False

                if mx is None:
                    if mn is not None or hz is not None or az is not None or hs is not None:
                        metrics_sane = False
                    continue

                if not (_finite(mx) and _finite(mn) and _finite(hz) and _finite(hs)):
                    metrics_sane = False
                    continue
                if float(mn) > float(mx) + 0.11:
                    metrics_sane = False
                if not (-0.001 <= float(hs) <= 1.001):
                    metrics_sane = False
                if az is None or not _finite(az):
                    horizon_ok = False
                else:
                    d = abs((float(az) - center + 180.0) % 360.0 - 180.0)
                    if d > 7.6:
                        horizon_ok = False

        emit(
            "TERRAIN.SECTORS",
            req=["REQ-0003"],
            detail={
                "n_sectors": len(sectors),
                "dims_ok": bool(dims_ok),
                "names_ok": bool(names_ok),
                "metrics_sane": bool(metrics_sane),
                "horizon_ok": bool(horizon_ok),
                "full_void_count": int(full_void_count),
                "void_null_ok": bool(void_null_ok),
            },
        )
    except Exception:
        return


def prove_four_spirits(args, result):
    try:
        if not isinstance(result, dict):
            return
        facing = args.get("facing_deg")
        meso = args.get("meso_km", 8.0)
        if facing is None:
            return
        meso = float(meso)
        expected_keys = {"back", "front", "left", "right", "left_vs_right"}
        keys_ok = set(result.keys()) == expected_keys
        metrics_ok = bool(keys_ok)

        values = {}
        for side in ("back", "front", "left", "right"):
            d = result.get(side)
            if not isinstance(d, dict):
                metrics_ok = False
                values[side] = None
                continue
            rel = d.get("rel_elev_m")
            dist = d.get("dist_km")
            cont = d.get("continuity")
            if not (_finite(rel) and _finite(dist) and _finite(cont)):
                metrics_ok = False
                values[side] = None
                continue
            if not (-0.001 <= float(cont) <= 1.001):
                metrics_ok = False
            if not (-0.001 <= float(dist) <= meso + 0.02):
                metrics_ok = False
            values[side] = float(rel)

        lv = result.get("left_vs_right")
        lv_ok = False
        if _finite(lv):
            if values.get("left") is not None and values.get("right") is not None:
                lv_ok = abs(float(lv) - (values["left"] - values["right"])) <= 0.11
            else:
                lv_ok = False
        else:
            metrics_ok = False

        left_v = values.get("left")
        right_v = values.get("right")
        back_v = values.get("back")
        front_v = values.get("front")

        emit(
            "TERRAIN.SPIRITS",
            req=["REQ-0004"],
            detail={
                "facing_deg": float(facing) % 360.0,
                "left_rel_elev_m": left_v,
                "right_rel_elev_m": right_v,
                "back_rel_elev_m": back_v,
                "front_rel_elev_m": front_v,
                "left_gt_right": bool(left_v is not None and right_v is not None and left_v > right_v),
                "left_lt_right": bool(left_v is not None and right_v is not None and left_v < right_v),
                "metrics_ok": bool(metrics_ok),
                "lv_ok": bool(lv_ok),
            },
        )
    except Exception:
        return


def prove_dragon_vein(args, result):
    try:
        grid = args.get("grid")
        x0 = args.get("x0")
        y0 = args.get("y0")
        z0 = args.get("z0")
        if grid is None or x0 is None or y0 is None:
            return

        path = list(getattr(result, "path", []))
        length_km = float(getattr(result, "length_km"))
        drop_m = float(getattr(result, "drop_m"))
        bends = int(getattr(result, "bends"))
        saddles = int(getattr(result, "saddles"))
        peak_elev = float(getattr(result, "peak_elev"))

        if path:
            first_ok = abs(path[0][0] - x0) < 1e-6 and abs(path[0][1] - y0) < 1e-6
        else:
            first_ok = False

        total = 0.0
        for p, q in zip(path[:-1], path[1:]):
            total += math.hypot(q[0] - p[0], q[1] - p[1])
        length_consistent = abs(total / 1000.0 - length_km) <= 0.03

        z0f = float(z0) if z0 is not None else float("nan")
        drop_consistent = True
        if math.isfinite(z0f) and math.isfinite(peak_elev) and math.isfinite(drop_m):
            drop_consistent = abs((peak_elev - z0f) - drop_m) <= 0.21

        nonnegative = bool(bends >= 0 and saddles >= 0 and length_km >= 0.0)

        steps = args.get("steps_m")
        if steps is None:
            steps = (500.0, 1000.0, 2000.0)
        else:
            steps = tuple(float(s) for s in steps)

        best = None
        if math.isfinite(z0f):
            for step in steps:
                for ang in range(0, 360, 45):
                    dx = math.cos(math.radians(ang)) * step
                    dy = math.sin(math.radians(ang)) * step
                    try:
                        zz = grid.point_value(x0 + dx, y0 + dy)
                    except Exception:
                        continue
                    if _finite(zz):
                        zzf = float(zz)
                        if best is None or zzf > best:
                            best = zzf

        soft_local_max = False
        flat_local_max = False
        rising_neighbor = False
        if best is not None and math.isfinite(z0f):
            diff_up = best - z0f
            diff_down = z0f - best
            soft_local_max = bool(0.05 < diff_down < 1.0)
            flat_local_max = bool(abs(diff_up) <= 0.02)
            rising_neighbor = bool(diff_up > 0.5)

        emit(
            "TERRAIN.VEIN",
            req=["REQ-0005"],
            detail={
                "path_first_ok": bool(first_ok),
                "length_consistent": bool(length_consistent),
                "drop_consistent": bool(drop_consistent),
                "nonnegative": bool(nonnegative),
                "length_km": length_km,
                "drop_m": drop_m if math.isfinite(drop_m) else None,
                "bends": bends,
                "saddles": saddles,
                "soft_local_max": bool(soft_local_max),
                "flat_local_max": bool(flat_local_max),
                "rising_neighbor": bool(rising_neighbor),
            },
        )
    except Exception:
        return


def prove_point_description(args, result):
    try:
        grid = args.get("grid")
        x0 = args.get("x0")
        y0 = args.get("y0")
        if grid is None or x0 is None or y0 is None or not isinstance(result, dict):
            return

        col, row = ~grid.transform @ (x0, y0)
        r, c = int(row), int(col)
        h, w = grid.data.shape
        inside = bool(0 <= r < h and 0 <= c < w)

        center_finite = False
        single = False
        if inside:
            center_finite = bool(np.isfinite(grid.data[r, c]))
            try:
                total_finite = int(np.isfinite(grid.data).sum())
            except Exception:
                total_finite = -1
            single = bool(center_finite and total_finite == 1)

        slope = result.get("slope_deg")
        aspect = result.get("aspect_deg")
        slope_present = _finite(slope)
        aspect_present = _finite(aspect)
        slope_f = float(slope) if slope_present else None
        aspect_f = float(aspect) if aspect_present else None

        south_aspect_ok = bool(
            slope_present
            and aspect_present
            and 170.0 <= float(aspect) <= 190.0
            and 10.0 <= float(slope) <= 12.0
        )

        emit(
            "TERRAIN.POINT",
            req=["REQ-0006"],
            detail={
                "outside_grid": bool(not inside),
                "center_finite": bool(center_finite),
                "single_measured_pixel": bool(single),
                "shape": result.get("shape"),
                "slope_present": bool(slope_present),
                "aspect_present": bool(aspect_present),
                "slope_deg": slope_f,
                "aspect_deg": aspect_f,
                "south_aspect_ok": south_aspect_ok,
            },
        )
    except Exception:
        return


def prove_measure_site(args, result):
    try:
        if not isinstance(result, dict):
            return

        point_unmeasured = result.get("elev_m") is None
        vein = result.get("dragon_vein")
        vein_none = vein is None
        has_four_spirits = result.get("four_spirits") is not None
        sectors = result.get("sectors") or []
        point_block = result.get("point")
        sectors_ok = len(sectors) == 24
        normal_result_ok = bool(
            (not point_unmeasured)
            and sectors_ok
            and isinstance(point_block, dict)
            and isinstance(vein, dict)
        )

        notes_raw = result.get("terrain_notes") or []
        if isinstance(notes_raw, str):
            notes_text = notes_raw
        else:
            notes_text = " ".join(str(x) for x in notes_raw)
        has_dem_note = bool("высота точки" in notes_text and "не измерен" in notes_text)

        emit(
            "TERRAIN.MEASURE",
            req=["REQ-0007"],
            detail={
                "point_unmeasured": bool(point_unmeasured),
                "dragon_vein_is_none": bool(vein_none),
                "has_four_spirits": bool(has_four_spirits),
                "has_dem_note": bool(has_dem_note),
                "sectors_24": bool(sectors_ok),
                "normal_result_ok": normal_result_ok,
            },
        )
    except Exception:
        return


PROVE = {
    "geosite.terrain:polar_frame": prove_polar,
    "geosite.terrain:sector_slice": prove_sector_slice,
    "geosite.terrain:mountain_sectors": prove_mountain_sectors,
    "geosite.terrain:four_spirits": prove_four_spirits,
    "geosite.terrain:dragon_vein": prove_dragon_vein,
    "geosite.terrain:point_description": prove_point_description,
    "geosite.terrain:measure_site": prove_measure_site,
}

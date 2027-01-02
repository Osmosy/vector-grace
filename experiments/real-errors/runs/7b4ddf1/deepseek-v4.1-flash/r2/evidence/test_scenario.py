from __future__ import annotations

import copy
import math


def _base_pack(marker: str) -> dict:
    return {
        "schema": "site_pack/1",
        "query": {"input": marker, "kind": "point", "resolved_by": "probe"},
        "site": {"lat": 0.0, "lon": 0.0, "elev_m": 30.0, "precision": "point", "utm_epsg": 32630},
        "orientation": {
            "facing_true_deg": 180.0,
            "facing_mountain": "午",
            "sitting_mountain": "子",
            "source": "model",
            "confidence": "low",
            "near_boundary": False,
        },
        "chart_year": {"value": 2026, "source": "current_year"},
        "sectors": [
            {
                "mountain": "子",
                "from_deg": 352.5,
                "to_deg": 7.5,
                "rings": [
                    {
                        "r_km": [2.0, 8.0],
                        "max_rel_elev_m": 10.0,
                        "mean_rel_elev_m": 2.0,
                        "horizon_deg": 0.5,
                        "hill_share": 0.2,
                        "water_share": None,
                        "peaks": [],
                    }
                ],
            }
        ],
        "four_spirits": {
            "tortoise": {"rel_elev_m": 5.0, "dist_km": 2.0, "continuity": 0.5},
            "bird": {"rel_elev_m": 0.0, "dist_km": 1.0, "continuity": 0.2},
            "dragon": {"rel_elev_m": 3.0, "dist_km": 1.5, "continuity": 0.4},
            "tiger": {"rel_elev_m": 2.0, "dist_km": 1.2, "continuity": 0.3},
            "dragon_vs_tiger": 1.0,
        },
        "water": [
            {
                "id": "osm-A-river",
                "name": "A",
                "kind": "river",
                "nearest_m": 500.0,
                "in_mountain": "坤",
                "out_mountain": "辰",
                "bend": "outer",
                "crossings_2km": 2,
                "crossing_angle_deg": 90.0,
                "loop": None,
                "confluences": [],
                "flow_chosen": "downstream_toward_end",
                "flow_rule": 1,
                "flow_confidence": "high",
                "water_mouth": None,
            }
        ],
        "quality": {"dem": "test", "warnings": [], "notes": []},
        "algo": {"water": "3.1.0", "terrain": "2.0.0"},
        "attribution": [],
    }


def test_probe_validate_invariant_edge_cases():
    from geosite import validate as V

    p = _base_pack("PROBE_I07_PARTIAL_HIDDEN")
    w = p["water"][0]
    w["visible"] = True
    w["hidden_share"] = 0.1
    w["crossings_2km"] = 2
    w["crossing_angle_deg"] = 90.0
    w["out_mountain"] = w["in_mountain"]
    V.validate(p)

    p = _base_pack("PROBE_I07_SHALLOW_ANGLE")
    w = p["water"][0]
    w["visible"] = True
    w["crossings_2km"] = 2
    w["crossing_angle_deg"] = 10.0
    w["out_mountain"] = w["in_mountain"]
    V.validate(p)

    p = _base_pack("PROBE_I05_LOW_TURN")
    p["water"][0]["loop"] = {
        "gap_m": 300.0,
        "along_m": 2000.0,
        "ratio": 6.7,
        "turn_deg": 90.0,
        "area_k": 1.0,
    }
    V.validate(p)

    p = _base_pack("PROBE_I05_LOW_AREA")
    p["water"][0]["loop"] = {
        "gap_m": 300.0,
        "along_m": 2000.0,
        "ratio": 6.7,
        "turn_deg": 360.0,
        "area_k": 0.01,
    }
    V.validate(p)

    p = _base_pack("PROBE_I10_NULL_CONF")
    p["water"][0]["water_mouth"] = {
        "mountain": "乙",
        "closure_index": 0.01,
        "enclosure": 0.01,
        "closure_confidence": None,
        "width_m": 100.0,
        "left_hill_m": 1.0,
        "right_hill_m": 1.0,
        "width_capped": False,
        "capped_sides": 0,
    }
    V.validate(p)

    p = _base_pack("PROBE_I04_CAPPED2_NOFLAG")
    p["water"][0]["water_mouth"] = {
        "mountain": "乙",
        "closure_index": 0.4,
        "enclosure": 0.4,
        "closure_confidence": "low",
        "width_m": 4000.0,
        "left_hill_m": 10.0,
        "right_hill_m": 10.0,
        "width_capped": False,
        "capped_sides": 2,
    }
    V.validate(p)


def test_probe_ask_empty_and_nonempty(monkeypatch):
    import urllib.error
    from geosite import water

    class Resp:
        def __init__(self, payload: bytes):
            self.payload = payload

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def read(self):
            return self.payload

    monkeypatch.setattr(water.time, "sleep", lambda *a, **k: None)

    def all_empty(req, timeout=0):
        return Resp(b'{"elements": []}')

    monkeypatch.setattr(water.urllib.request, "urlopen", all_empty)
    try:
        water._ask("PROBE_ASK_ALL_EMPTY", retries=1, timeout=1)
    except Exception:
        pass

    def one_empty_others_fail(req, timeout=0):
        url = getattr(req, "full_url", str(req))
        if "maps.mail.ru" in url:
            return Resp(b'{"elements": []}')
        raise urllib.error.URLError("probe mirror down")

    monkeypatch.setattr(water.urllib.request, "urlopen", one_empty_others_fail)
    try:
        water._ask("PROBE_ASK_ONE_EMPTY", retries=1, timeout=1)
    except Exception:
        pass

    def first_nonempty(req, timeout=0):
        return Resp(b'{"elements": [{"type": "way", "id": 1}]}')

    monkeypatch.setattr(water.urllib.request, "urlopen", first_nonempty)
    try:
        water._ask("PROBE_ASK_NONEMPTY", retries=1, timeout=1)
    except Exception:
        pass


def _site():
    import numpy as np
    from pyproj import Transformer

    lat, lon = 51.5138, -0.0984
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    x0, y0 = tr.transform(lon, lat)
    return lat, lon, np.array([x0, y0], dtype=float)


def _lonlat_from_relative(site_xy, points):
    from pyproj import Transformer

    inv = Transformer.from_crs("EPSG:32630", "EPSG:4326", always_xy=True)
    out = []
    for dx, dy in points:
        lon, lat = inv.transform(float(site_xy[0] + dx), float(site_xy[1] + dy))
        out.append((lon, lat))
    return out


def test_probe_mouth_profile_tangent():
    import numpy as np
    from affine import Affine
    from geosite import water
    from geosite.dem import DemGrid

    lat, lon, site_xy = _site()
    n, res = 241, 100.0
    half = n * res / 2.0
    x_origin = float(site_xy[0] - half)
    y_top = float(site_xy[1] + half)

    cols = np.arange(n, dtype=float)
    rows = np.arange(n, dtype=float)
    xs = x_origin + (cols + 0.5) * res
    ys = y_top - (rows + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)

    rx = xx - float(site_xy[0]) - 8000.0
    ry = yy - float(site_xy[1])
    nx = 3000.0 / math.hypot(3000.0, 1000.0)
    ny = 1000.0 / math.hypot(3000.0, 1000.0)
    along_normal = rx * nx + ry * ny
    z = 100.0 + np.maximum(0.0, np.abs(along_normal) - 200.0) * 0.2

    grid = DemGrid(
        z.astype("float32"),
        Affine(res, 0.0, x_origin, 0.0, -res, y_top),
        "EPSG:32630",
        res,
    )

    rel = [
        (-8200.0, 1000.0),
        (-1000.0, 1000.0),
        (1000.0, -1000.0),
        (7000.0, 3000.0),
        (8000.0, 0.0),
        (8200.0, -600.0),
    ]
    coords = _lonlat_from_relative(site_xy, rel)
    feature = water.MergedLine(
        "osm-probe-mouth-river",
        "PROBE-MOUTH-TANGENT",
        "river",
        coords,
        1,
        False,
        0.0,
        uid="probe-mouth",
        tags={"waterway": "river", "tidal": "yes"},
        geom="line",
    )

    water.measure_feature(
        feature,
        site_xy=site_xy,
        lat=lat,
        lon=lon,
        epsg=32630,
        grid=grid,
        meso_radius_m=8000.0,
    )


def test_probe_dem_regression():
    import numpy as np
    from affine import Affine
    from geosite import water
    from geosite.dem import DemGrid

    lat, lon, site_xy = _site()
    n, res = 201, 100.0
    half = n * res / 2.0
    x_origin = float(site_xy[0] - half)
    y_top = float(site_xy[1] + half)

    cols = np.arange(n, dtype=float)
    rows = np.arange(n, dtype=float)
    xs = x_origin + (cols + 0.5) * res
    ys = y_top - (rows + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + 0.01 * (xx - float(site_xy[0]))

    grid = DemGrid(
        z.astype("float32"),
        Affine(res, 0.0, x_origin, 0.0, -res, y_top),
        "EPSG:32630",
        res,
    )

    rel = [(float(x), 0.0) for x in range(-5000, 5001, 500)]
    coords = _lonlat_from_relative(site_xy, rel)
    feature = water.MergedLine(
        "osm-probe-dem-river",
        "PROBE-DEM",
        "river",
        coords,
        1,
        False,
        0.0,
        uid="probe-dem",
        tags={"waterway": "river"},
        geom="line",
    )

    water.measure_feature(
        feature,
        site_xy=site_xy,
        lat=lat,
        lon=lon,
        epsg=32630,
        grid=grid,
    )


def test_probe_area_metric():
    from geosite import water

    lat, lon, site_xy = _site()
    rel = [
        (-200.0, -200.0),
        (200.0, -200.0),
        (200.0, 200.0),
        (-200.0, 200.0),
        (-200.0, -200.0),
    ]
    coords = _lonlat_from_relative(site_xy, rel)
    feature = water.MergedLine(
        "osm-probe-area-lake",
        "PROBE-AREA",
        "lake",
        coords,
        1,
        False,
        0.0,
        uid="probe-area",
        tags={"natural": "water"},
        geom="area",
    )

    water.measure_feature(
        feature,
        site_xy=site_xy,
        lat=lat,
        lon=lon,
        epsg=32630,
        grid=None,
    )

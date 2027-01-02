from __future__ import annotations

import math

import numpy as np
from affine import Affine
from pyproj import Transformer

from geosite import water
from geosite.dem import DemGrid
from geosite.water import Feature

EPSG = 32631
SITE_XY = np.array([5000.0, 5000.0])
_TO_WGS = Transformer.from_crs(f"EPSG:{EPSG}", "EPSG:4326", always_xy=True)
_SITE_LON, _SITE_LAT = _TO_WGS.transform(float(SITE_XY[0]), float(SITE_XY[1]))


def _lonlat(dx: float, dy: float) -> tuple[float, float]:
    lon, lat = _TO_WGS.transform(float(SITE_XY[0] + dx), float(SITE_XY[1] + dy))
    return lon, lat


def _feature(name: str, local_points, tags=None, *, kind: str = "river", osm_id: int = 1):
    coords = [_lonlat(float(x), float(y)) for x, y in local_points]
    return Feature(osm_id, "way", name, kind, dict(tags or {}), coords, False)


def _measure_one(feature):
    merged = water.merge_by_name([feature])
    if not merged:
        return None
    return water.measure_feature(
        merged[0],
        site_xy=SITE_XY,
        lat=float(_SITE_LAT),
        lon=float(_SITE_LON),
        epsg=EPSG,
        grid=None,
        meso_radius_m=8000.0,
    )


def _way_element(osm_id: int, name: str, local_points, tags=None):
    geometry = []
    for x, y in local_points:
        lon, lat = _lonlat(float(x), float(y))
        geometry.append({"lon": lon, "lat": lat})
    merged_tags = {"waterway": "river", "name": name}
    merged_tags.update(tags or {})
    return {
        "type": "way",
        "id": int(osm_id),
        "tags": merged_tags,
        "geometry": geometry,
    }


def _circle_with_neck(radius_m: float = 1200.0, neck_m: float = 250.0, step_deg: float = 6.0):
    pts = []
    angle = 0.0
    while angle <= 360.0 + 1e-9:
        a = math.radians(angle)
        pts.append((radius_m * math.sin(a), radius_m * (1.0 - math.cos(a))))
        angle += step_deg
    pts.append((neck_m / 2.0, -neck_m / 2.0))
    return np.array(pts, dtype=float)


def test_proof_hidden_and_geometry():
    covered = _feature(
        "Proof Hidden Mix",
        [(-200.0, 0.0), (-20.0, 0.0)],
        {"waterway": "river", "tunnel": "culvert"},
        osm_id=701,
    )
    open_part = _feature(
        "Proof Hidden Mix",
        [(-19.0, 0.0), (0.0, 0.0)],
        {"waterway": "river"},
        osm_id=702,
    )
    merged = water.merge_by_name([covered, open_part])
    if merged:
        water.measure_feature(
            merged[0],
            site_xy=SITE_XY,
            lat=float(_SITE_LAT),
            lon=float(_SITE_LON),
            epsg=EPSG,
            grid=None,
        )

    pure = _feature(
        "Proof Hidden Pure",
        [(100.0, 300.0), (200.0, 300.0)],
        {"waterway": "river", "tunnel": "culvert"},
        osm_id=703,
    )
    _measure_one(pure)

    straight_pts = [(float(x), 500.0) for x in range(-3000, 3001, 200)]
    straight = _feature(
        "Proof Straight",
        straight_pts,
        {"waterway": "river"},
        osm_id=704,
    )
    _measure_one(straight)


def test_proof_loops():
    ring = _circle_with_neck()

    inside_local = ring - np.array([0.0, 1200.0])
    outside_local = ring - np.array([0.0, -600.0])

    inside = _feature(
        "Proof Loop Inside",
        [(float(x), float(y)) for x, y in inside_local],
        {"waterway": "river"},
        osm_id=711,
    )
    outside = _feature(
        "Proof Loop Outside",
        [(float(x), float(y)) for x, y in outside_local],
        {"waterway": "river"},
        osm_id=712,
    )

    _measure_one(inside)
    _measure_one(outside)


def _flow_grid():
    n, res = 200, 50.0
    xs = (np.arange(n, dtype="float32") + 0.5) * res
    col = xs / 100.0
    data = np.tile(col, (n, 1)).astype("float32")
    affine = Affine(res, 0.0, 0.0, 0.0, -res, n * res)
    return DemGrid(data, affine, f"EPSG:{EPSG}", res)


def test_proof_flow_conflict_and_agreement_share():
    grid = _flow_grid()

    target_pts = [(float(x), 0.0) for x in range(-1000, 1001, 100)]
    a_pts = [(2500.0, 1500.0), (500.0, 1500.0)]
    b_pts = [(2500.0, -1500.0), (500.0, -1500.0)]

    payload = {
        "elements": [
            _way_element(801, "Proof Flow Target", target_pts),
            _way_element(802, "Proof Flow Agree A", a_pts),
            _way_element(803, "Proof Flow Agree B", b_pts),
        ]
    }

    water.measure_water(
        float(_SITE_LAT),
        float(_SITE_LON),
        epsg=EPSG,
        grid=grid,
        site_xy=SITE_XY,
        payload=payload,
        radius_m=8000,
        allow_network=False,
    )


def test_proof_tidal_direction_and_alias():
    payload = {
        "elements": [
            _way_element(
                901,
                "Proof Tidal",
                [(-500.0, 0.0), (0.0, 0.0), (500.0, 0.0)],
                {"tidal": "yes"},
            ),
            _way_element(
                902,
                "Proof Direction",
                [(-500.0, 300.0), (0.0, 300.0), (500.0, 300.0)],
                {"direction": "backward"},
            ),
            _way_element(
                903,
                "Proof Unknown",
                [(-500.0, -300.0), (0.0, -300.0), (500.0, -300.0)],
            ),
            _way_element(
                904,
                "River ProofTideAlias",
                [(-1200.0, 900.0), (-600.0, 900.0), (0.0, 900.0)],
            ),
            _way_element(
                905,
                "The ProofTideAlias",
                [(10.0, 900.0), (210.0, 900.0)],
                {"tidal": "yes"},
            ),
        ]
    }

    water.measure_water(
        float(_SITE_LAT),
        float(_SITE_LON),
        epsg=EPSG,
        grid=None,
        site_xy=SITE_XY,
        payload=payload,
        radius_m=8000,
        allow_network=False,
    )


def test_proof_mouth_one_side_capped():
    n, res = 201, 50.0
    xs = (np.arange(n, dtype="float32") + 0.5) * res
    col = 100.0 + np.maximum(0.0, 5000.0 - xs) * 0.5
    data = np.tile(col, (n, 1)).astype("float32")
    affine = Affine(res, 0.0, 0.0, 0.0, -res, n * res)
    grid = DemGrid(data, affine, f"EPSG:{EPSG}", res)

    water._water_mouth(
        grid,
        np.array([0.0, 0.0]),
        np.array([0.0, -100.0]),
        SITE_XY,
    )

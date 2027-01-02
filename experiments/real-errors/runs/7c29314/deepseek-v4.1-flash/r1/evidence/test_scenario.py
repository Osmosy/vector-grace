from __future__ import annotations

import numpy as np
from affine import Affine
from pyproj import Transformer

from geosite import water
from geosite.dem import DemGrid
from geosite.water import Feature, MergedLine, WaterMetrics


LAT = 51.5138
LON = -0.0984
EPSG = 32630

_TO_UTM = Transformer.from_crs("EPSG:4326", f"EPSG:{EPSG}", always_xy=True)
_FROM_UTM = Transformer.from_crs(f"EPSG:{EPSG}", "EPSG:4326", always_xy=True)
SITE_XY = np.array(_TO_UTM.transform(LON, LAT))


def _ll(dx: float, dy: float):
    lon, lat = _FROM_UTM.transform(SITE_XY[0] + dx, SITE_XY[1] + dy)
    return (lon, lat)


def _feature(name: str, coords_utm, kind: str = "river", osm_id: int = 1):
    coords = [_ll(float(x), float(y)) for x, y in coords_utm]
    feature = Feature(osm_id, "way", name, kind, {}, coords, False)
    feature.key = f"osm-{name}-{kind}-{osm_id}"
    return feature


def _metric(name: str, kind: str, nearest: float = 100.0):
    return WaterMetrics(
        id=f"osm-{name}-{kind}-{nearest}",
        name=name,
        kind=kind,
        order=None,
        nearest_m=float(nearest),
        in_mountain=None,
        out_mountain=None,
        bend=None,
        bend_kind=None,
        curvature_radius_m=None,
        straight_at_site=False,
        confluences=[],
        water_mouth=None,
        outflow_visible=None,
        flow_dem_dir=None,
        flow_osm_dir=None,
        flow_agree=None,
        flow_chosen=None,
        flow_rule=None,
        flow_confidence=None,
        dem_slope_m_per_km=None,
        dem_slope_snr=None,
        dem_reason=None,
        tidal=None,
        tidal_source=None,
        source="osm",
        coords=[],
    )


def _geometry(points):
    out = []
    for dx, dy in points:
        lon, lat = _ll(float(dx), float(dy))
        out.append({"lon": lon, "lat": lat})
    return out


def test_merge_prepend_piece():
    long_coords = [(float(x), 0.0) for x in range(0, 501, 50)]
    short_coords = [(-50.0, 0.0), (0.0, 0.0)]
    long_piece = _feature("Prepend", long_coords, osm_id=1)
    short_piece = _feature("Prepend", short_coords, osm_id=2)
    water.merge_by_name([long_piece, short_piece])


def test_one_entry_per_name_keeps_kinds_apart():
    water._one_entry_per_name([
        _metric("Mixed", "river", 100.0),
        _metric("Mixed", "canal", 300.0),
    ])


def test_one_entry_per_name_merges_same_kind():
    water._one_entry_per_name([
        _metric("SameKind", "river", 100.0),
        _metric("SameKind", "river", 300.0),
    ])


def test_confluence_same_watercourse_ignored():
    first = _feature("SelfRiver", [(-500.0, 0.0), (500.0, 0.0)], osm_id=11)
    second = _feature("SelfRiver", [(0.0, -500.0), (0.0, 500.0)], osm_id=12)
    water.find_confluences([first, second], site_xy=SITE_XY, epsg=EPSG, radius_m=8000)


def test_confluence_different_watercourses_found():
    first = _feature("CrossA", [(-500.0, 0.0), (500.0, 0.0)], osm_id=21)
    second = _feature("CrossB", [(0.0, -500.0), (0.0, 500.0)], osm_id=22)
    water.find_confluences([first, second], site_xy=SITE_XY, epsg=EPSG, radius_m=8000)


def test_far_confluence_inside_water_radius():
    payload = {
        "elements": [
            {
                "type": "way",
                "id": 2001,
                "tags": {"waterway": "river", "name": "FarA"},
                "geometry": _geometry([(-6000.0, 4000.0), (6000.0, 4000.0)]),
            },
            {
                "type": "way",
                "id": 2002,
                "tags": {"waterway": "river", "name": "FarB"},
                "geometry": _geometry([(0.0, 2000.0), (0.0, 6000.0)]),
            },
        ]
    }
    water.measure_water(
        LAT,
        LON,
        epsg=EPSG,
        grid=None,
        site_xy=SITE_XY,
        radius_m=8000,
        allow_network=False,
        payload=payload,
    )


def test_line_of_sight_from_site_on_flat_grid():
    res = 100.0
    half = 12000.0
    n = int(2 * half / res) + 1
    data = np.full((n, n), 100.0, dtype="float32")
    transform = Affine(
        res, 0.0, float(SITE_XY[0] - half),
        0.0, -res, float(SITE_XY[1] + half),
    )
    grid = DemGrid(data, transform, f"EPSG:{EPSG}", res)

    coords = [
        _ll(-10000.0, 0.0),
        _ll(-5000.0, 0.0),
        _ll(0.0, 0.0),
        _ll(5000.0, 0.0),
        _ll(10000.0, 0.0),
    ]
    feature = Feature(3001, "way", "SightRiver", "river", {}, coords, False)
    feature.key = "osm-sightriver-river"
    water.measure_feature(
        feature,
        site_xy=SITE_XY,
        lat=LAT,
        lon=LON,
        epsg=EPSG,
        grid=grid,
    )


def test_hidden_flag_without_share():
    coords = [_ll(float(dx), 0.0) for dx in range(0, 401, 50)]
    feature = MergedLine(
        key="osm-flagburied-river",
        name="FlagBuried",
        kind="river",
        coords=coords,
        ways=3,
        hidden=True,
        hidden_share=None,
        tags={"waterway": "river"},
    )
    water.measure_feature(
        feature,
        site_xy=SITE_XY,
        lat=LAT,
        lon=LON,
        epsg=EPSG,
        grid=None,
    )


def test_clip_runs_single_inside_vertex():
    pts = np.array([[-20000.0, 0.0], [0.0, 0.0], [20000.0, 0.0]])
    water.clip_runs_near(pts, 12000.0)


def test_mouth_bank_height_is_profile_maximum():
    n = 141
    res = 50.0
    xs = (np.arange(n, dtype=float) + 0.5) * res
    dist = np.abs(xs - 3525.0)
    row = np.where((dist >= 100.0) & (dist <= 200.0), 30.0, 0.0)
    data = np.tile(row, (n, 1)).astype("float32")
    grid = DemGrid(
        data,
        Affine(res, 0.0, 0.0, 0.0, -res, n * res),
        "EPSG:32630",
        res,
    )
    water._water_mouth(
        grid,
        np.array([0.0, 0.0]),
        np.array([0.0, -100.0]),
        np.array([3525.0, 3525.0]),
    )

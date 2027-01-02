from __future__ import annotations

from types import SimpleNamespace

import numpy as np
from affine import Affine
from pyproj import Transformer

from geosite import pack, water, water_pack
from geosite.dem import DemGrid
from geosite.water import Feature, WaterMetrics

SITE_LAT = 51.5138
SITE_LON = -0.0984
EPSG = 32630

_FWD = Transformer.from_crs("EPSG:4326", f"EPSG:{EPSG}", always_xy=True)
_INV = Transformer.from_crs(f"EPSG:{EPSG}", "EPSG:4326", always_xy=True)


def _site_xy():
    return np.array(_FWD.transform(SITE_LON, SITE_LAT))


def _rel_to_wgs(site_xy, rel_points):
    return [
        _INV.transform(float(site_xy[0] + dx), float(site_xy[1] + dy))
        for dx, dy in rel_points
    ]


def _feature(name, coords, *, kind="river", tags=None, geom="line", closed=False, osm_id=1):
    return Feature(
        osm_id=osm_id,
        osm_type="way",
        name=name,
        kind=kind,
        tags=tags or {},
        coords=coords,
        closed=closed,
        geom=geom,
    )


def _rect_rel(cx, cy, hx, hy):
    return [
        (cx - hx, cy - hy),
        (cx + hx, cy - hy),
        (cx + hx, cy + hy),
        (cx - hx, cy + hy),
        (cx - hx, cy - hy),
    ]


def _linear_grid(site_xy, slope_m_per_m):
    res = 100.0
    n = 101
    half = 5050.0
    x0 = float(site_xy[0]) - half
    y_top = float(site_xy[1]) + half
    xs = x0 + (np.arange(n) + 0.5) * res
    z = 100.0 + slope_m_per_m * (xs - float(site_xy[0]))
    data = np.tile(z.astype("float32"), (n, 1))
    return DemGrid(data, Affine(res, 0, x0, 0, -res, y_top), f"EPSG:{EPSG}", res)


def _visibility_grid():
    res = 100.0
    n = 160
    x0 = -500.0
    y_top = 15800.0
    xs = x0 + (np.arange(n) + 0.5) * res
    ys = y_top - (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    data = np.full((n, n), 100.0, dtype="float32")
    data[(np.abs(xx - 6500.0) < 500.0) & (np.abs(yy - 2500.0) < 500.0)] = 300.0
    return DemGrid(data, Affine(res, 0, x0, 0, -res, y_top), f"EPSG:{EPSG}", res)


def test_scenario_water_shares_and_polygons():
    site_xy = _site_xy()

    big = _feature(
        "SC_BIG_WATER",
        _rel_to_wgs(site_xy, _rect_rel(0.0, 1000.0, 100.0, 100.0)),
        kind="lake",
        tags={"natural": "water"},
        geom="area",
        closed=True,
        osm_id=101,
    )
    small = _feature(
        "SC_SMALL_POND",
        _rel_to_wgs(site_xy, _rect_rel(0.0, 1200.0, 10.0, 10.0)),
        kind="lake",
        tags={"natural": "water"},
        geom="area",
        closed=True,
        osm_id=102,
    )
    closed_line = _feature(
        "SC_CLOSED_RIVER_LINE",
        _rel_to_wgs(site_xy, _rect_rel(0.0, 1000.0, 150.0, 150.0)),
        kind="river",
        tags={"waterway": "river", "area": "no"},
        geom="line",
        closed=True,
        osm_id=103,
    )
    open_stream = _feature(
        "SC_OPEN_STREAM",
        _rel_to_wgs(site_xy, [(-200.0, 800.0), (0.0, 900.0), (200.0, 1000.0)]),
        kind="stream",
        tags={"waterway": "stream"},
        geom="line",
        closed=False,
        osm_id=104,
    )
    straight = _feature(
        "SC_STRAIGHT_LINE",
        _rel_to_wgs(site_xy, [(0.0, 800.0), (0.0, 1200.0)]),
        kind="river",
        tags={"waterway": "river"},
        geom="line",
        closed=False,
        osm_id=105,
    )

    water_pack.polygon_features([big, closed_line, open_stream, small])
    water_pack.sector_water_share(
        [big], epsg=EPSG, site_xy=site_xy, ring_m=(500.0, 2000.0)
    )
    water_pack.sector_water_share(
        [small], epsg=EPSG, site_xy=site_xy, ring_m=(500.0, 2000.0)
    )
    water_pack.sector_water_share(
        [closed_line], epsg=EPSG, site_xy=site_xy, ring_m=(500.0, 2000.0)
    )
    water_pack.linear_water_by_sector(
        [straight], epsg=EPSG, site_xy=site_xy, ring_m=(500.0, 2000.0)
    )


def test_scenario_measure_feature_edges():
    site_xy = _site_xy()

    long_chord = _feature(
        "SC_LONG_CHORD",
        _rel_to_wgs(site_xy, [(-10000.0, 0.0), (10000.0, 0.0)]),
        kind="river",
        tags={"waterway": "river"},
        geom="line",
        closed=False,
        osm_id=201,
    )
    water.measure_feature(
        long_chord,
        site_xy=site_xy,
        lat=SITE_LAT,
        lon=SITE_LON,
        epsg=EPSG,
        grid=None,
    )

    oneway = _feature(
        "SC_FLOW_ONEWAY",
        _rel_to_wgs(site_xy, [(-1000.0, 0.0), (0.0, 0.0), (1000.0, 0.0)]),
        kind="river",
        tags={"waterway": "river", "oneway": "yes"},
        geom="line",
        closed=False,
        osm_id=202,
    )
    water.measure_feature(
        oneway,
        site_xy=site_xy,
        lat=SITE_LAT,
        lon=SITE_LON,
        epsg=EPSG,
        grid=None,
    )

    river_rel = [(float(x), 0.0) for x in range(-2000, 2001, 100)]
    agree = _feature(
        "SC_FLOW_AGREE",
        _rel_to_wgs(site_xy, river_rel),
        kind="river",
        tags={"waterway": "river"},
        geom="line",
        closed=False,
        osm_id=203,
    )
    disagree = _feature(
        "SC_FLOW_DISAGREE",
        _rel_to_wgs(site_xy, river_rel),
        kind="river",
        tags={"waterway": "river"},
        geom="line",
        closed=False,
        osm_id=204,
    )

    water.measure_feature(
        agree,
        site_xy=site_xy,
        lat=SITE_LAT,
        lon=SITE_LON,
        epsg=EPSG,
        grid=_linear_grid(site_xy, -0.008),
    )
    water.measure_feature(
        disagree,
        site_xy=site_xy,
        lat=SITE_LAT,
        lon=SITE_LON,
        epsg=EPSG,
        grid=_linear_grid(site_xy, 0.008),
    )

    vis_site = np.array([5000.0, 5000.0])
    dense_rel = [(float(x), 0.0) for x in range(-10000, 10001, 500)]
    visible_river = _feature(
        "SC_VIS_RIVER",
        _rel_to_wgs(vis_site, dense_rel),
        kind="river",
        tags={"waterway": "river"},
        geom="line",
        closed=False,
        osm_id=205,
    )
    water.measure_feature(
        visible_river,
        site_xy=vis_site,
        lat=0.0,
        lon=0.0,
        epsg=EPSG,
        grid=_visibility_grid(),
    )


def test_scenario_to_objects_fields():
    metric = WaterMetrics(
        id="osm-SC-object-river",
        name="SC Object River",
        kind="river",
        order=None,
        nearest_m=100.0,
        in_mountain=None,
        out_mountain=None,
        bend="outer",
        bend_kind="loop",
        curvature_radius_m=1000.0,
        straight_at_site=False,
        confluences=[
            {
                "with": "SC Partner",
                "dist_m": 50.0,
                "mountain": "子",
                "kind": "confluence",
            }
        ],
        water_mouth=None,
        outflow_visible=None,
        flow_dem_dir="downstream_toward_end",
        flow_osm_dir="downstream_toward_end",
        flow_agree=True,
        flow_chosen="downstream_toward_end",
        flow_rule=3,
        flow_confidence="high",
        dem_slope_m_per_km=-0.083,
        dem_slope_snr=0.39,
        dem_reason="no_dem_values",
        tidal=None,
        tidal_source=None,
        source="openstreetmap",
        coords=[(-0.1, 51.5), (-0.09, 51.5)],
    )
    water_pack.to_objects([metric])


def test_scenario_pack_helpers(tmp_path):
    objects = [
        SimpleNamespace(id="r_near", kind="river", nearest_m=2500.0, confluences=[]),
        SimpleNamespace(id="r_far", kind="river", nearest_m=3500.0, confluences=[]),
        SimpleNamespace(id="lake_near", kind="lake", nearest_m=800.0, confluences=[]),
        SimpleNamespace(id="lake_far", kind="lake", nearest_m=1500.0, confluences=[]),
        SimpleNamespace(id="culvert_far", kind="culvert", nearest_m=2000.0, confluences=[]),
        SimpleNamespace(
            id="river_far_conf",
            kind="river",
            nearest_m=5000.0,
            confluences=[{"with": "X", "dist_m": 10.0, "mountain": "子"}],
        ),
    ]
    pack.trim_water(objects)

    pack._prune(
        {
            "tidal": None,
            "dem_reason": None,
            "closure_index": None,
            "foo": None,
            "empty_list": [],
            "x": 1,
        }
    )

    class _DummyObject:
        def __init__(self, ident):
            self.id = ident

        def model_dump(self, mode="json"):
            return {"id": self.id}

    dummy = _DummyObject("sc-water")
    geometry = {"sc-water": [[100.0, 200.0], [300.0, 400.0]]}
    pack.write_water_geojson(tmp_path / "water.geojson", [dummy], geometry)

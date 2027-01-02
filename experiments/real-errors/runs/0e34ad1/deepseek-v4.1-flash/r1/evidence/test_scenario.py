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

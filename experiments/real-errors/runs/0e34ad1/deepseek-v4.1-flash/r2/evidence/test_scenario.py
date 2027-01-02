import math

import numpy as np
from pyproj import Transformer

from geosite import water
from geosite.water import Feature

SITE_LAT = 51.5
SITE_LON = -0.1
EPSG = 32630

_FORWARD = Transformer.from_crs("EPSG:4326", f"EPSG:{EPSG}", always_xy=True)
_INVERSE = Transformer.from_crs(f"EPSG:{EPSG}", "EPSG:4326", always_xy=True)
_SITE_XY = np.array(_FORWARD.transform(SITE_LON, SITE_LAT), dtype=float)


def _coords_from_rel(rel_points):
    rel = np.asarray(rel_points, dtype=float)
    xs = _SITE_XY[0] + rel[:, 0]
    ys = _SITE_XY[1] + rel[:, 1]
    lons, lats = _INVERSE.transform(xs, ys)
    return list(zip(lons, lats))


def _feature(name, rel_points=None, coords=None, kind="river", tags=None, osm_id=1):
    if coords is None:
        coords = _coords_from_rel(rel_points)
    return Feature(osm_id, "way", name, kind, tags or {}, coords, False)


def test_merge_chain_with_pieces_on_both_ends():
    lon0 = -0.10
    lat0 = 51.5
    middle = Feature(
        11, "way", "PROBE_CHAIN", "river", {},
        [(lon0 + i * 0.001, lat0) for i in range(11)], False
    )
    upstream = Feature(
        12, "way", "PROBE_CHAIN", "river", {},
        [(lon0 - 0.001, lat0), (lon0, lat0)], False
    )
    downstream = Feature(
        13, "way", "PROBE_CHAIN", "river", {},
        [(lon0 + 0.010, lat0), (lon0 + 0.011, lat0)], False
    )
    water.merge_by_name(features=[middle, upstream, downstream])


def test_merge_anonymous_contiguous_pieces():
    lon0 = -0.10
    lat0 = 51.5
    a = Feature(
        21, "way", None, "river", {},
        [(lon0, lat0), (lon0 + 0.001, lat0)], False
    )
    b = Feature(
        22, "way", None, "river", {},
        [(lon0 + 0.001, lat0), (lon0 + 0.002, lat0)], False
    )
    water.merge_by_name(features=[a, b])


def test_sparse_segment_crosses_circle():
    pts = np.array([[-3000.0, 1000.0], [3000.0, 1000.0]], dtype=float)
    water._crossings_with_circle(pts=pts, radius=2000.0)


def test_hidden_feature_measurement():
    f = _feature(
        "PROBE_CULVERT",
        rel_points=[[-500.0, 0.0], [-100.0, 0.0]],
        tags={"tunnel": "culvert"},
        osm_id=31,
    )
    water.measure_feature(
        feature=f,
        site_xy=_SITE_XY,
        lat=SITE_LAT,
        lon=SITE_LON,
        epsg=EPSG,
        grid=None,
    )


def test_bend_and_straight_features():
    straight = _feature(
        "PROBE_STRAIGHT",
        rel_points=[[-3000.0, 0.0], [0.0, 0.0], [3000.0, 0.0]],
        tags={"direction": "forward"},
        osm_id=41,
    )
    water.measure_feature(
        feature=straight,
        site_xy=_SITE_XY,
        lat=SITE_LAT,
        lon=SITE_LON,
        epsg=EPSG,
        grid=None,
    )

    inner = _feature(
        "PROBE_INNER",
        rel_points=[[866.025, -500.0], [1000.0, 0.0], [866.025, 500.0]],
        tags={"direction": "forward"},
        osm_id=42,
    )
    water.measure_feature(
        feature=inner,
        site_xy=_SITE_XY,
        lat=SITE_LAT,
        lon=SITE_LON,
        epsg=EPSG,
        grid=None,
    )

    outer = _feature(
        "PROBE_OUTER",
        rel_points=[[4133.975, 500.0], [4000.0, 0.0], [4133.975, -500.0]],
        tags={"direction": "forward"},
        osm_id=43,
    )
    water.measure_feature(
        feature=outer,
        site_xy=_SITE_XY,
        lat=SITE_LAT,
        lon=SITE_LON,
        epsg=EPSG,
        grid=None,
    )


def test_loop_containing_site():
    left = [[-500.0, y] for y in range(-1000, 1001, 100)]
    top = [[x, 1000.0] for x in range(-400, 501, 100)]
    right = [[500.0, y] for y in range(900, -1001, -100)]
    pts = np.array(left + top + right, dtype=float)
    water._detect_loop(pts=pts)


class _VisibilityWallGrid:
    probe_role = "visibility_wall"

    def __init__(self, site_xy, exit_xy):
        self.site_xy = np.asarray(site_xy, dtype=float)
        self.probe_exit_xy = np.asarray(exit_xy, dtype=float)

    def point_value(self, x, y):
        sx, sy = self.site_xy
        ex, ey = self.probe_exit_xy
        if abs(x - (sx + 2000.0)) <= 300.0 and abs(y - sy) <= 500.0:
            return 500.0
        if abs(x - ex) < 10.0 and 500.0 <= abs(y - sy) < 1500.0:
            return 500.0
        return 0.0


def test_outflow_visibility_and_straight_mouth():
    exit_xy = _SITE_XY + np.array([8000.0, 0.0], dtype=float)
    grid = _VisibilityWallGrid(_SITE_XY, exit_xy)
    f = _feature(
        "PROBE_VISIBILITY",
        rel_points=[[-3000.0, 0.0], [10000.0, 0.0]],
        tags={"direction": "forward"},
        osm_id=51,
    )
    water.measure_feature(
        feature=f,
        site_xy=_SITE_XY,
        lat=SITE_LAT,
        lon=SITE_LON,
        epsg=EPSG,
        grid=grid,
    )


class _MouthOrientationGrid:
    probe_role = "mouth_orientation"

    def __init__(self, exit_xy):
        self.exit_xy = np.asarray(exit_xy, dtype=float)
        self.probe_exit_xy = self.exit_xy

    def point_value(self, x, y):
        ex, ey = self.exit_xy
        dx = x - ex
        dy = y - ey
        if abs(dy) < 200.0 and 150.0 <= abs(dx) < 2000.0:
            return 500.0
        return 0.0


def test_mouth_width_uses_local_flow_direction():
    rel = [[0.0, 1000.0], [100.0, 1000.0], [7600.0, 1000.0], [7600.0, 2600.0]]
    exit_y = math.sqrt(8000.0 ** 2 - 7600.0 ** 2)
    exit_xy = _SITE_XY + np.array([7600.0, exit_y], dtype=float)
    grid = _MouthOrientationGrid(exit_xy)
    f = _feature(
        "PROBE_MOUTH_ORIENTATION",
        rel_points=rel,
        tags={"direction": "forward"},
        osm_id=61,
    )
    water.measure_feature(
        feature=f,
        site_xy=_SITE_XY,
        lat=SITE_LAT,
        lon=SITE_LON,
        epsg=EPSG,
        grid=grid,
    )


class _LinearXGrid:
    def __init__(self, site_xy):
        self.site_xy = np.asarray(site_xy, dtype=float)

    def point_value(self, x, y):
        return -(float(x) - float(self.site_xy[0])) / 100.0


def test_flow_convention_share_two_opposite_orientations():
    grid = _LinearXGrid(_SITE_XY)
    forward = _feature(
        "FLOW_FORWARD",
        rel_points=[[0.0, 0.0], [1000.0, 0.0]],
        osm_id=71,
    )
    backward = _feature(
        "FLOW_BACKWARD",
        rel_points=[[1000.0, 0.0], [0.0, 0.0]],
        osm_id=72,
    )
    water.flow_convention_share(
        features=[forward, backward],
        grid=grid,
        epsg=EPSG,
        min_drop_m=1.0,
    )

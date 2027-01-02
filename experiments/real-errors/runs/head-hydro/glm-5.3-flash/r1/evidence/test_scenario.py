"""Сценарные вызовы для проверки требований к geosite.hydro (без assert)."""

import numpy as np

from geosite import hydro
from geosite.water import WaterMetrics


def _metric(name, kind, nearest_m, coords):
    return WaterMetrics(
        id=f"osm-{name}", name=name, kind=kind, order=None, nearest_m=nearest_m,
        in_mountain=None, out_mountain=None, bend=None, bend_kind=None,
        curvature_radius_m=None, straight_at_site=False, confluences=[], water_mouth=None,
        outflow_visible=None, flow_dem_dir=None, flow_osm_dir=None, flow_agree=None,
        flow_chosen=None, flow_rule=None, flow_confidence=None, dem_slope_m_per_km=None,
        dem_slope_snr=None, dem_reason=None, tidal=None, tidal_source=None, source="osm",
        coords=coords)


def test_req1_nearest_is_not_the_rule():
    reaches = [
        {"distance_m": 120.0, "ORD_STRA": 1, "ORD_CLAS": 3, "DIS_AV_CMS": 0.18, "HYRIV_ID": 1},
        {"distance_m": 380.0, "ORD_STRA": 5, "ORD_CLAS": 1, "DIS_AV_CMS": 89.9, "HYRIV_ID": 2},
    ]
    hydro.site_reach(51.5138, -0.0984, reaches=reaches)


def test_req1_tie_break_by_discharge():
    reaches = [
        {"distance_m": 100.0, "ORD_STRA": 5, "ORD_CLAS": 2, "DIS_AV_CMS": 50.0, "HYRIV_ID": 1},
        {"distance_m": 900.0, "ORD_STRA": 5, "ORD_CLAS": 1, "DIS_AV_CMS": 200.0, "HYRIV_ID": 2},
    ]
    hydro.site_reach(51.5138, -0.0984, reaches=reaches)


def test_req1_radius_two_km():
    """Фильтр 2 км: bbox участка B попадает в окно, но геометрия дальше 2 км — не в выдаче."""

    class _Rec:
        def __init__(self, d):
            self._d = d

        def as_dict(self):
            return self._d

    class _Shape:
        def __init__(self, pts):
            self.points = pts

    class _Reader:
        def __init__(self, items):
            self._items = items

        def shape(self, i):
            return _Shape(self._items[i][0])

        def record(self, i):
            return _Rec(self._items[i][1])

    # A: русло через точку (51.50, -0.095), порядок 8 — в радиусе
    a_points = [(-0.11, 51.50), (-0.08, 51.50)]
    a_record = {"HYRIV_ID": 1, "ORD_STRA": 8, "ORD_CLAS": 1, "DIS_AV_CMS": 2807.0}
    # B: диагональ, чей bbox накрывает окно поиска, но геометрия в ~8 км западнее
    b_points = [(-0.30, 51.49), (-0.25, 51.53)]
    b_record = {"HYRIV_ID": 2, "ORD_STRA": 9, "ORD_CLAS": 1, "DIS_AV_CMS": 9000.0}
    reader = _Reader([(a_points, a_record), (b_points, b_record)])
    index = np.array([
        [0, -0.11, 51.50, -0.08, 51.50],
        [1, -0.30, 51.49, -0.25, 51.53],
    ], dtype=np.float32)
    hydro.reaches_within(51.50, -0.095, max_km=2.0, reader=reader, index=index)


def test_req2_assign_follows_geometry():
    points = [(-0.100, 51.500), (-0.095, 51.500), (-0.090, 51.500)]
    reach = {"order": 5, "discharge_m3s": 89.9, "distance_m": 300.0, "_points": points}
    along = _metric("Thames", "river", 460.0, [(-0.100, 51.5002), (-0.095, 51.5002),
                                               (-0.090, 51.5002)])
    aside = _metric("Fleet", "river", 404.0, [(-0.100, 51.509), (-0.095, 51.509)])
    dock = _metric("Dock", "dock", 200.0, [(-0.100, 51.5002), (-0.095, 51.5002)])
    hydro.assign([aside, along, dock], reach)


def test_req2_no_guess_when_geometry_disagrees():
    reach = {"order": 5, "discharge_m3s": 89.9, "distance_m": 1500.0,
             "_points": [(-0.100, 51.520), (-0.090, 51.520)]}
    far = _metric("Far", "river", 300.0, [(-0.100, 51.500), (-0.090, 51.500)])
    hydro.assign([far], reach)


def test_req2_short_reach_along_long_river_counts_from_reach():
    reach = {"order": 7, "discharge_m3s": 1757.0, "distance_m": 800.0,
             "_points": [(0.00, 51.50), (0.01, 51.50), (0.02, 51.50)]}
    river = _metric("LongRiver", "river", 500.0,
                    [(0.005 * x, 51.5 + 0.0001 * x) for x in range(-2, 30)])
    hydro.assign([river], reach)


def test_req2_nothing_to_match():
    reach = {"order": 5, "discharge_m3s": 89.9, "distance_m": 300.0, "_points": []}
    m = _metric("Thames", "river", 400.0, [(-0.1, 51.5), (-0.09, 51.5)])
    hydro.assign([m], reach)


def test_req4_no_reach_at_all():
    m = _metric("Thames", "river", 400.0, [(-0.1, 51.5), (-0.09, 51.5)])
    hydro.assign([m], None)


def test_req3_distance_perpendicular():
    hydro._distance_m(51.6045, -0.1, [(-0.25, 51.6), (0.05, 51.6)])


def test_req3_distance_metres():
    hydro._distance_m(51.5, -0.1, [(-0.1, 51.51), (-0.1, 51.52)])

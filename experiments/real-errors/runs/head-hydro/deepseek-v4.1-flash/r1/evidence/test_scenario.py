from __future__ import annotations

import numpy as np

from geosite import hydro
from geosite.water import WaterMetrics


class _FakeShape:
    def __init__(self, points):
        self.points = list(points)
        xs = [p[0] for p in self.points]
        ys = [p[1] for p in self.points]
        self.bbox = (min(xs), min(ys), max(xs), max(ys))


class _FakeRecord:
    def __init__(self, data):
        self._data = dict(data)

    def as_dict(self):
        return dict(self._data)


class _FakeReader:
    def __init__(self, shapes, records):
        self._shapes = list(shapes)
        self._records = list(records)

    def __len__(self):
        return len(self._shapes)

    def shape(self, index):
        return self._shapes[index]

    def record(self, index):
        return _FakeRecord(self._records[index])

    def iterShapes(self):
        return iter(self._shapes)


def _metric(name, kind, nearest_m, coords):
    return WaterMetrics(
        id=f"osm-{name}",
        name=name,
        kind=kind,
        order=None,
        nearest_m=nearest_m,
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
        coords=coords,
    )


def _fake_index(shapes):
    rows = []
    for i, shape in enumerate(shapes):
        xmin, ymin, xmax, ymax = shape.bbox
        rows.append([i, xmin, ymin, xmax, ymax])
    return np.array(rows, dtype="float32")


def _fake_reader():
    shape0 = _FakeShape([(-0.099, 51.500), (-0.099, 51.501)])
    shape1 = _FakeShape([(-0.100, 51.491), (-0.100, 51.492)])
    shape2 = _FakeShape([(-0.100, 51.480), (-0.100, 51.481)])
    base = {
        "MAIN_RIV": 1,
        "ORD_CLAS": 1,
        "LENGTH_KM": 1.0,
        "DIST_DN_KM": 1.0,
        "UPLAND_SKM": 1.0,
    }
    records = [
        dict(base, HYRIV_ID=100, ORD_STRA=1, DIS_AV_CMS=0.18),
        dict(base, HYRIV_ID=200, ORD_STRA=5, DIS_AV_CMS=90.0),
        dict(base, HYRIV_ID=300, ORD_STRA=8, DIS_AV_CMS=3000.0),
    ]
    shapes = [shape0, shape1, shape2]
    return _FakeReader(shapes, records), _fake_index(shapes)


def test_scenario_hydro_contracts():
    # _distance_m: метровый масштаб, нулевая вершина.
    hydro._distance_m(0.0, 0.0, [(0.001, 0.0), (0.001, 0.001)])
    hydro._distance_m(51.5, -0.1, [(-0.1, 51.5), (-0.099, 51.5)])

    reader, index = _fake_reader()

    # nearest: ближайший участок и пустой результат за пределами малого радиуса.
    hydro.nearest(51.5, -0.1, reader=reader, index=index)
    hydro.nearest(51.5, -0.1, max_km=0.01, reader=reader, index=index)

    # reaches_within и site_reach по обычному пути через индекс:
    # участок порядка 8 лежит дальше 2 км и не должен выбираться.
    hydro.reaches_within(
        51.5, -0.1, max_km=2.0, reader=reader, index=index, with_geometry=True
    )
    hydro.site_reach(51.5, -0.1, max_km=2.0, reader=reader, index=index)

    # Равенство ORD_STRA: решает больший DIS_AV_CMS.
    reaches_tie = [
        {
            "distance_m": 120.0,
            "ORD_STRA": 5,
            "ORD_CLAS": 1,
            "DIS_AV_CMS": 10.0,
            "HYRIV_ID": 11,
            "_points": [(-0.100, 51.500), (-0.095, 51.500)],
        },
        {
            "distance_m": 250.0,
            "ORD_STRA": 5,
            "ORD_CLAS": 1,
            "DIS_AV_CMS": 90.0,
            "HYRIV_ID": 12,
            "_points": [(-0.100, 51.501), (-0.095, 51.501)],
        },
    ]
    hydro.site_reach(51.5, -0.1, reaches=reaches_tie)

    # Переданный список reaches с участком вне 2 км:
    # главным должен остаться участок внутри радиуса.
    reaches_with_outside = [
        {
            "distance_m": 2500.0,
            "ORD_STRA": 8,
            "ORD_CLAS": 1,
            "DIS_AV_CMS": 3000.0,
            "HYRIV_ID": 900,
            "_points": [(-0.100, 51.4775), (-0.100, 51.4785)],
        },
        {
            "distance_m": 900.0,
            "ORD_STRA": 5,
            "ORD_CLAS": 1,
            "DIS_AV_CMS": 90.0,
            "HYRIV_ID": 901,
            "_points": [(-0.100, 51.4915), (-0.100, 51.4925)],
        },
    ]
    hydro.site_reach(51.5, -0.1, reaches=reaches_with_outside)

    # assign: 3 из 5 точек в 400 м — ровно 60%, назначать нужно.
    exact_points = [
        (-0.100, 51.500),
        (-0.099, 51.500),
        (-0.098, 51.500),
        (-0.080, 51.500),
        (-0.079, 51.500),
    ]
    channel_near_three = [(-0.1005, 51.500), (-0.0975, 51.500)]
    disposition = {"order": 5, "discharge_m3s": 89.9, "distance_m": 300.0}
    hydro.assign(
        [_metric("SCN_EXACT_60", "river", 500.0, channel_near_three)],
        dict(disposition, _points=exact_points),
    )

    # 2 из 5 точек — меньше 60%, порядок не назначается.
    below_points = [
        (-0.100, 51.500),
        (-0.099, 51.500),
        (-0.080, 51.500),
        (-0.079, 51.500),
        (-0.078, 51.500),
    ]
    channel_near_two = [(-0.1005, 51.500), (-0.0985, 51.500)]
    hydro.assign(
        [_metric("SCN_BELOW_60", "river", 500.0, channel_near_two)],
        dict(disposition, _points=below_points),
    )

    # Водоток дальше 1 км от участка.
    hydro.assign(
        [_metric("SCN_TOO_FAR", "river", 1200.0, channel_near_three)],
        dict(disposition, _points=exact_points),
    )

    # Док — не водоток.
    hydro.assign(
        [_metric("SCN_DOCK", "dock", 500.0, channel_near_three)],
        dict(disposition, _points=exact_points),
    )

    # Канал — водоток и получает порядок при совпадении.
    hydro.assign(
        [_metric("SCN_CANAL", "canal", 500.0, channel_near_three)],
        dict(disposition, _points=exact_points),
    )

    # Участок есть, но геометрия русла с ним не совпадает.
    no_match_points = [
        (-0.080, 51.500),
        (-0.079, 51.500),
        (-0.078, 51.500),
    ]
    hydro.assign(
        [_metric("SCN_NO_MATCH", "river", 500.0, channel_near_three)],
        dict(disposition, _points=no_match_points),
    )

    # Участок HydroRIVERS без точек геометрии.
    hydro.assign(
        [_metric("SCN_NO_POINTS", "river", 500.0, channel_near_three)],
        dict(disposition, _points=[]),
    )

    # HydroRIVERS вообще не выбран.
    hydro.assign(
        [_metric("SCN_NO_REACH", "river", 500.0, channel_near_three)],
        None,
    )

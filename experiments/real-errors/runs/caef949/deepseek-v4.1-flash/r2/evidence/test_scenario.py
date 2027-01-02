from __future__ import annotations

import math

import numpy as np

from geosite import water
from geosite.water import Feature, MergedLine, WaterMetrics


CRS = 32631


def _site_xy(lat=0.0, lon=0.0):
    return water.to_utm([(lon, lat)], CRS)[0]


class _ProfileGrid:
    def __init__(self, mode):
        self.mode = mode

    def point_value(self, x, y):
        ay = abs(float(y))
        if self.mode == "valley":
            return 0.6 * ay
        if self.mode == "flat":
            return 0.0
        if self.mode == "one_cap":
            return 0.6 * float(y) if float(y) > 0.0 else 90.0 * 0.0
        if self.mode == "low_enclosure":
            if ay < 1e-9:
                return 0.0
            if ay >= 2999.9:
                return 20.1
            return 0.5
        return 0.0


def test_probe_loop_rules():
    n = 80
    end_angle = 2.0 * math.pi - 0.5
    pts = np.array([
        [300.0 * math.sin(t), 300.0 * (1.0 - math.cos(t))]
        for t in np.linspace(0.0, end_angle, n)
    ])
    water._detect_loop(pts, offset_deg=0.0)

    straight = np.column_stack([
        np.linspace(-1000.0, 1000.0, 60),
        np.zeros(60),
    ])
    water._detect_loop(straight, offset_deg=0.0)
    water.loop_confidence(3.05, 200.0, 0.06)


def test_probe_water_mouth_cases():
    site_xy = np.array([-1000.0, 0.0])
    exit_pt = np.array([1000.0, 0.0])
    flow_pt = np.array([900.0, 0.0])
    for mode in ("valley", "flat", "one_cap", "low_enclosure"):
        water._water_mouth(
            _ProfileGrid(mode), exit_pt, flow_pt, site_xy, offset_deg=0.0
        )


def test_probe_area_feature_with_hole():
    outer = [
        (-0.005, -0.005),
        (0.005, -0.005),
        (0.005, 0.005),
        (-0.005, 0.005),
        (-0.005, -0.005),
    ]
    hole = [
        (0.003, -0.003),
        (0.004, -0.003),
        (0.004, -0.002),
        (0.003, -0.002),
        (0.003, -0.003),
    ]
    feature = Feature(
        osm_id=910001,
        osm_type="relation",
        name="Probe Pond",
        kind="lake",
        tags={"natural": "water"},
        coords=outer,
        closed=True,
        geom="area",
        holes=[hole],
        source="osm_relation",
    )
    water.measure_feature(
        feature,
        site_xy=_site_xy(),
        lat=0.0,
        lon=0.0,
        crs=CRS,
        grid=None,
    )


def test_probe_linear_relation_parse():
    payload = {
        "elements": [
            {
                "type": "relation",
                "id": 920001,
                "tags": {
                    "type": "waterway",
                    "waterway": "river",
                    "name": "Probe River Relation",
                },
                "members": [
                    {
                        "type": "way",
                        "ref": 920002,
                        "role": "main_stream",
                        "geometry": [
                            {"lon": 0.0, "lat": 0.0},
                            {"lon": 0.001, "lat": 0.0},
                        ],
                    },
                    {
                        "type": "way",
                        "ref": 920003,
                        "role": "main_stream",
                        "geometry": [
                            {"lon": 0.001, "lat": 0.0},
                            {"lon": 0.002, "lat": 0.001},
                        ],
                    },
                ],
            }
        ]
    }
    water.parse_features(payload, lat=0.0, lon=0.0, radius_m=8000.0)


def test_probe_merge_names_hidden_and_tags():
    features = [
        Feature(
            osm_id=930001,
            osm_type="way",
            name="Probe Merge River",
            kind="river",
            tags={
                "waterway": "river",
                "culvert": "yes",
                "tunnel": "yes",
                "covered": "culvert",
                "underground": "yes",
                "location": "underground",
            },
            coords=[(0.0, 0.0), (0.001, 0.0)],
            closed=False,
            geom="line",
        ),
        Feature(
            osm_id=930002,
            osm_type="way",
            name="Probe Merge River",
            kind="river",
            tags={"waterway": "river"},
            coords=[(0.0011, 0.0), (0.002, 0.0)],
            closed=False,
            geom="line",
        ),
        Feature(
            osm_id=930003,
            osm_type="way",
            name="Probe Tag River",
            kind="river",
            tags={"waterway": "river", "tidal": "yes"},
            coords=[(0.0, 0.0), (0.001, 0.0)],
            closed=False,
            geom="line",
        ),
        Feature(
            osm_id=930004,
            osm_type="way",
            name="Probe Tag River",
            kind="river",
            tags={"waterway": "river", "tidal": "no"},
            coords=[(0.0011, 0.0), (0.002, 0.0)],
            closed=False,
            geom="line",
        ),
        Feature(
            osm_id=930005,
            osm_type="way",
            name="Probe Area Pond",
            kind="lake",
            tags={"natural": "water"},
            coords=[
                (0.010, 0.010),
                (0.012, 0.010),
                (0.012, 0.012),
                (0.010, 0.012),
                (0.010, 0.010),
            ],
            closed=True,
            geom="area",
        ),
        Feature(
            osm_id=930006,
            osm_type="way",
            name="Probe Area Pond",
            kind="lake",
            tags={"natural": "water"},
            coords=[
                (0.020, 0.020),
                (0.022, 0.020),
                (0.022, 0.022),
                (0.020, 0.022),
                (0.020, 0.020),
            ],
            closed=True,
            geom="area",
        ),
    ]
    water.merge_by_name(features, near=(0.0, 0.0))


def test_probe_confluences_and_waterbody_links():
    line_a = MergedLine(
        key="ProbeA",
        name="ProbeA",
        kind="river",
        coords=[(-0.001, 0.0), (0.001, 0.0)],
        ways=1,
        hidden=False,
        geom="line",
    )
    line_b = MergedLine(
        key="ProbeB",
        name="ProbeB",
        kind="river",
        coords=[(0.0, -0.001), (0.0, 0.001)],
        ways=1,
        hidden=False,
        geom="line",
    )
    area_conc = MergedLine(
        key="ProbeArea",
        name="ProbeArea",
        kind="river",
        coords=[
            (-0.0005, -0.0005),
            (0.0005, -0.0005),
            (0.0005, 0.0005),
            (-0.0005, 0.0005),
            (-0.0005, -0.0005),
        ],
        ways=1,
        hidden=False,
        geom="area",
    )
    water.find_confluences(
        [line_a, line_b, area_conc],
        site_xy=_site_xy(),
        crs=CRS,
        radius_m=8000.0,
    )

    lake = MergedLine(
        key="ProbeLake",
        name="Probe Lake",
        kind="lake",
        coords=[
            (-0.001, -0.001),
            (0.001, -0.001),
            (0.001, 0.001),
            (-0.001, 0.001),
            (-0.001, -0.001),
        ],
        ways=1,
        hidden=False,
        geom="area",
    )
    inflow = MergedLine(
        key="ProbeInflow",
        name="Probe Inflow",
        kind="river",
        coords=[(0.003, 0.0), (0.0, 0.0)],
        ways=1,
        hidden=False,
        geom="line",
    )
    water.find_waterbody_links(
        [lake, inflow],
        site_xy=_site_xy(),
        crs=CRS,
        radius_m=8000.0,
    )


def _metric(ident, name, coords, nearest, kind="river", geom="line"):
    return WaterMetrics(
        id=ident,
        name=name,
        kind=kind,
        order=None,
        nearest_m=nearest,
        in_mountain=None,
        out_mountain=None,
        bend=None,
        bend_kind=None,
        curvature_radius_m=None,
        straight_at_site=None,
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
        geom=geom,
    )


def test_probe_one_entry_per_name():
    metrics = [
        _metric(
            "probe-short",
            "Probe Coverage River",
            [(0.0, 0.0), (0.0005, 0.0)],
            10.0,
        ),
        _metric(
            "probe-long",
            "Probe Coverage River",
            [(0.02, 0.0), (0.04, 0.0)],
            3000.0,
        ),
        _metric(
            "probe-area",
            "Probe Coverage River",
            [
                (0.001, 0.001),
                (0.0012, 0.001),
                (0.0012, 0.0012),
                (0.001, 0.0012),
                (0.001, 0.001),
            ],
            50.0,
            kind="lake",
            geom="area",
        ),
    ]
    water._one_entry_per_name(
        metrics,
        site_xy=_site_xy(),
        crs=CRS,
        radius_m=8000.0,
    )

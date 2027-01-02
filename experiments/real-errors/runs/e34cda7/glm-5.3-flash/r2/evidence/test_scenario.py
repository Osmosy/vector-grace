"""Сценарные вызовы для проверов: только вызывают код, без assert."""

import math

import numpy as np
import pytest

from geosite import water
from geosite.water import Feature


def make(name, coords, kind="river", tags=None, osm_id=1, geom="line"):
    f = Feature(osm_id, "way", name, kind, tags or {}, coords, False, geom)
    f.key = f"osm-{name}-{kind}-{osm_id}"
    return f


# --- REQ-0001..0004: водные врата ---

def _grid(fn, n=141, res=50.0):
    from affine import Affine
    from geosite.dem import DemGrid
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = fn(xx, yy)
    return DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)


def test_scenario_mouth_v_valley():
    g = _grid(lambda xx, yy: 100.0 + np.abs(xx) * np.tan(np.radians(30.0)))
    water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                       np.array([g.data.shape[1] * 25.0, g.data.shape[0] * 25.0]))


def test_scenario_mouth_flat():
    g = _grid(lambda xx, yy: np.full_like(xx, 100.0))
    water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                       np.array([g.data.shape[1] * 25.0, g.data.shape[0] * 25.0]))


def test_scenario_mouth_gentle_valley_low_enclosure():
    """Пологая долина: enclosure < 0.05, борта найдены (capped_sides = 0)."""
    g = _grid(lambda xx, yy: 100.0 + np.abs(xx) * np.tan(np.radians(1.0)))
    water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                       np.array([g.data.shape[1] * 25.0, g.data.shape[0] * 25.0]))


def test_scenario_mouth_steep_valley_high_enclosure():
    g = _grid(lambda xx, yy: 100.0 + np.abs(xx) * np.tan(np.radians(45.0)))
    water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                       np.array([g.data.shape[1] * 25.0, g.data.shape[0] * 25.0]))


# --- REQ-0005, REQ-0006, REQ-0020: петля ---

def _circle_with_neck(radius_m=1200.0, neck_m=250.0, step_deg=6.0):
    pts = []
    angle = 0.0
    while angle <= 360.0:
        a = math.radians(angle)
        pts.append((radius_m * math.sin(a), radius_m * (1 - math.cos(a))))
        angle += step_deg
    pts.append((neck_m / 2, -neck_m / 2))
    return np.array(pts)


def test_scenario_loop_inside():
    ring = _circle_with_neck()
    water._detect_loop(ring - np.array([0.0, 1200.0]))


def test_scenario_loop_outside():
    ring = _circle_with_neck()
    water._detect_loop(ring - np.array([0.0, -600.0]))


def test_scenario_loop_straight():
    pts = np.array([[x, 0.0] for x in range(0, 10000, 100)])
    water._detect_loop(pts)


def test_scenario_loop_gentle_sine():
    x = np.linspace(0, 20000, 400)
    pts = np.column_stack([x - 10000, 300 * np.sin(x / 2000)])
    water._detect_loop(pts)


def test_scenario_loop_far_from_site():
    ring = _circle_with_neck() + np.array([40000.0, 0.0])
    straight = np.array([[x, 0.0] for x in np.arange(-20000.0, 20001.0, 100.0)])
    pts = np.vstack([straight, ring])
    water._detect_loop(pts, near_site_m=3000.0)


# --- REQ-0007, REQ-0008: слияния ---

def test_scenario_confluence_two_lines():
    a = make("A", [(-0.10, 51.50), (-0.095, 51.50)], osm_id=11)
    b = make("B", [(-0.0975, 51.495), (-0.0975, 51.505)], osm_id=22)
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site = np.array(tr.transform(-0.0975, 51.50))
    water.find_confluences([a, b], site_xy=site, epsg=32630, radius_m=5000)


def test_scenario_confluence_same_river():
    a = make("R", [(-0.10, 51.502), (-0.095, 51.502)], osm_id=1)
    b = make("R", [(-0.10, 51.498), (-0.095, 51.498)], osm_id=2)
    a.uid, b.uid = "r-1", "r-2"
    a.key = b.key = "osm-r-river"
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site = np.array(tr.transform(-0.0975, 51.50))
    water.find_confluences([a, b], site_xy=site, epsg=32630, radius_m=5000)


def test_scenario_confluence_area_excluded():
    ring = [(lon, lat) for lon, lat in
            [(-0.101, 51.499), (-0.095, 51.499), (-0.095, 51.501), (-0.101, 51.501), (-0.101, 51.499)]]
    lake = make("Lake", ring, kind="lake", tags={"natural": "water"}, osm_id=99, geom="area")
    line = make("A", [(-0.10, 51.50), (-0.095, 51.50)], osm_id=11)
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site = np.array(tr.transform(-0.0975, 51.50))
    water.find_confluences([lake, line], site_xy=site, epsg=32630, radius_m=5000)


def test_scenario_confluence_double_crossing():
    a = make("A", [(-0.11, 51.50), (-0.09, 51.50)], osm_id=11)
    b = make("B", [(-0.105, 51.494), (-0.095, 51.506), (-0.093, 51.494)], osm_id=22)
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site = np.array(tr.transform(-0.10, 51.50))
    water.find_confluences([a, b], site_xy=site, epsg=32630, radius_m=5000)


def test_scenario_confluence_close_merged():
    a = make("A", [(-0.110, 51.500), (-0.090, 51.500)], osm_id=31)
    b = make("B", [(-0.1000, 51.495), (-0.1000, 51.505)], osm_id=32)
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site = np.array(tr.transform(-0.10, 51.50))
    water.find_confluences([a, b], site_xy=site, epsg=32630, radius_m=5000)


def test_scenario_confluence_cap():
    river = make("R", [(-0.12, 51.500), (-0.06, 51.500)], osm_id=51)
    tribs = [make(f"T{i}", [(-0.115 + i * 0.01, 51.495), (-0.115 + i * 0.01, 51.505)], osm_id=60 + i)
             for i in range(8)]
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site = np.array(tr.transform(-0.10, 51.50))
    water.find_confluences([river] + tribs, site_xy=site, epsg=32630, radius_m=5000)


# --- REQ-0009, REQ-0010, REQ-0012, REQ-0021, REQ-0022: measure_feature ---

def test_scenario_measure_culvert_by_share():
    coords = [(-0.100 + 0.0005 * i, 51.5004) for i in range(6)]
    buried = water.MergedLine("osm-buried", "Buried", "river", coords, 3, False,
                              hidden_share=0.93, tags={"waterway": "river"})
    site = water.to_utm([(-0.100, 51.500)], 32630)[0]
    water.measure_feature(buried, site_xy=site, lat=51.500, lon=-0.100, epsg=32630, grid=None)


def test_scenario_measure_river_low_share():
    coords = [(-0.100 + 0.0005 * i, 51.5004) for i in range(6)]
    mixed = water.MergedLine("osm-mixed", "Mixed", "river", coords, 2, False,
                             hidden_share=0.1, tags={"waterway": "river", "tunnel": "culvert"})
    site = water.to_utm([(-0.100, 51.500)], 32630)[0]
    water.measure_feature(mixed, site_xy=site, lat=51.500, lon=-0.100, epsg=32630, grid=None)


def test_scenario_measure_culvert_all_hidden():
    coords = [(-0.100 + 0.0004 * i, 51.5004) for i in range(8)]
    buried = water.MergedLine("osm-buried2", "Buried2", "river", coords, 3, True,
                              hidden_share=None, tags={"waterway": "river", "tunnel": "culvert"})
    site = water.to_utm([(-0.100, 51.500)], 32630)[0]
    water.measure_feature(buried, site_xy=site, lat=51.500, lon=-0.100, epsg=32630, grid=None)


def test_scenario_measure_tidal_rule2():
    piece = water.MergedLine("osm-t", "Т", "river",
                             [(-0.100, 51.500), (-0.097, 51.500)], 1, False,
                             tags={"waterway": "river", "tidal": "yes"})
    site = water.to_utm([(-0.10, 51.50)], 32630)[0]
    water.measure_feature(piece, site_xy=site, lat=51.50, lon=-0.10, epsg=32630, grid=None)


def test_scenario_measure_straight_line():
    coords = [(-0.01 + 0.0001 * i, 51.0) for i in range(100)]
    line = water.MergedLine("osm-straight", "Straight", "river", coords, 1, False, tags={})
    site = water.to_utm([(-0.005, 51.0)], 32630)[0]
    water.measure_feature(line, site_xy=site, lat=51.0, lon=-0.005, epsg=32630, grid=None)


# --- REQ-0013, REQ-0014, REQ-0016: merge_by_name ---

def test_scenario_merge_contiguous():
    a = make("R", [(-0.10, 51.50), (-0.099, 51.50)])
    b = make("R", [(-0.0991, 51.50), (-0.098, 51.50)])
    water.merge_by_name([a, b])


def test_scenario_merge_distant():
    a = make("R", [(-0.10, 51.50), (-0.099, 51.50)])
    b = make("R", [(-0.05, 51.50), (-0.049, 51.50)])
    water.merge_by_name([a, b])


def test_scenario_merge_alias():
    a = make("River Loddon", [(-0.10, 51.50), (-0.0995, 51.50)])
    b = make("The Loddon", [(-0.0993, 51.50), (-0.0985, 51.50)], kind="stream")
    water.merge_by_name([a, b])


def test_scenario_merge_kind_priority():
    big = make("Волга", [(-0.100 + i * 0.001, 51.50) for i in range(30)], kind="stream")
    part = make("Волга", [(-0.07005, 51.50), (-0.065, 51.50)], kind="river")
    water.merge_by_name([big, part])


def test_scenario_merge_tags_near():
    tidal = make("T", [(-0.10, 51.50), (-0.099, 51.50)],
                 tags={"waterway": "river", "tidal": "yes"})
    dry = make("T", [(-0.0989, 51.50), (-0.098, 51.50)],
               tags={"waterway": "river", "tidal": "no"})
    water.merge_by_name([tidal, dry], near=(51.50, -0.10))


def test_scenario_merge_tags_no_near():
    open_part = make("C", [(-0.10, 51.50), (-0.099, 51.50)],
                     tags={"waterway": "river", "tidal": "yes"})
    culvert = make("C", [(-0.0989, 51.50), (-0.098, 51.50)],
                   tags={"waterway": "river", "tidal": "yes", "tunnel": "culvert"})
    water.merge_by_name([open_part, culvert])


def test_scenario_merge_uids():
    a = make("R", [(-0.10, 51.50), (-0.099, 51.50)], osm_id=1)
    b = make("R", [(-0.06, 51.50), (-0.059, 51.50)], osm_id=2)
    water.merge_by_name([a, b])


# --- REQ-0015: одна запись на имя ---

def test_scenario_one_entry_main_channel():
    site = water.to_utm([(0.0, 51.0)], 32630)[0]
    main = water.MergedLine("osm-r-river", "R", "river",
                            [(-0.004, 51.0004), (0.0, 51.0004), (0.009, 51.0004)], 5, False, 0.0,
                            uid="a", tags={})
    stub = water.MergedLine("osm-r-river", "R", "river",
                            [(-0.00020, 51.0002), (-0.00020, 51.0010)], 1, False, 0.0,
                            uid="b", tags={})
    m_main = water.measure_feature(main, site_xy=site, lat=51.0, lon=0.0, epsg=32630, grid=None)
    m_stub = water.measure_feature(stub, site_xy=site, lat=51.0, lon=0.0, epsg=32630, grid=None)
    if m_main is not None and m_stub is not None:
        water._one_entry_per_name([m_stub, m_main], site_xy=site, epsg=32630)


# --- REQ-0017: нарезка окна ---

def test_scenario_clip_runs():
    pts = np.array([[0.0, 0.0], [5000.0, 0.0], [20000.0, 0.0], [25000.0, 0.0]])
    water.clip_runs_near(pts, 12000.0)


def test_scenario_clip_near():
    pts = np.array([[x, 0.0] for x in np.arange(-20000.0, 20001.0, 500.0)])
    water.clip_near(pts, 12000.0)


# --- REQ-0018: доля воды ---

def test_scenario_water_share():
    ring = [(0.0, 0.0), (0.001, 0.0), (0.001, 0.001), (0.0, 0.001), (0.0, 0.0)]
    f = make("Pond", ring, kind="lake", tags={"natural": "water"}, osm_id=1, geom="area")
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site = np.array(tr.transform(0.0, 0.0))
    from geosite.water_pack import sector_water_share
    sector_water_share([f], epsg=32630, site_xy=site, ring_m=(500.0, 2000.0))


def test_scenario_water_share_linear():
    coords = [(-0.002, 0.0), (0.002, 0.0)]
    f = make("River", coords, kind="river", tags={"waterway": "river"}, osm_id=2, geom="line")
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site = np.array(tr.transform(0.0, 0.0))
    from geosite.water_pack import sector_water_share
    sector_water_share([f], epsg=32630, site_xy=site, ring_m=(500.0, 2000.0))


# --- REQ-0019: вход в водоём ---

def test_scenario_waterbody_link():
    ring = [(lon, lat) for lon, lat in
            [(-0.101, 51.499), (-0.095, 51.499), (-0.095, 51.501), (-0.101, 51.501), (-0.101, 51.499)]]
    lake = make("Lake", ring, kind="lake", tags={"natural": "water"}, osm_id=99, geom="area")
    river = make("River", [(-0.10, 51.49), (-0.098, 51.4995)], osm_id=11, geom="line")
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site = np.array(tr.transform(-0.098, 51.50))
    water.find_waterbody_links([lake, river], site_xy=site, epsg=32630, radius_m=8000)


# --- REQ-0011: приливность по руслу ---

def test_scenario_tidal_no_wide():
    metric = water.WaterMetrics(
        id="osm-thames-river", name="River Thames", kind="river", order=None, nearest_m=400.0,
        in_mountain=None, out_mountain=None, bend=None, bend_kind=None, curvature_radius_m=None,
        straight_at_site=True, confluences=[], water_mouth=None, outflow_visible=None,
        flow_dem_dir=None, flow_osm_dir=None, flow_agree=None, flow_chosen="downstream_toward_end",
        flow_rule=5, flow_confidence="medium", dem_slope_m_per_km=None, dem_slope_snr=None,
        dem_reason=None, tidal=None, tidal_source=None, source="openstreetmap",
        coords=[(-0.10, 51.51), (-0.09, 51.51)],
    )
    site = water.to_utm([(-0.10, 51.51)], 32630)[0]
    water._resolve_tidal_by_reach([metric], 51.51, -0.10, epsg=32630, site_xy=site,
                                  radius_m=8000, wide_payload=None, allow_network=False)

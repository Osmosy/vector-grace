"""Свои входы для лога: только вызывают код, без assert.

Функции проекта вызываются строго с их сигнатурой — никаких лишних
keyword-аргументов. Сценарии различаются самими входами (имена рек, геометрия),
профировщики выводят сценарий из args и result.
"""

import gzip
import json
import math

import numpy as np

from geosite import hydro, pack, water
from geosite.water import Feature


def make(name, coords, kind="river", tags=None, osm_id=1):
    f = Feature(osm_id, "way", name, kind, tags or {}, coords, False)
    f.key = f"osm-{name}-{kind}-{osm_id}"
    return f


# --- REQ-0001: склейка ---

def test_scenario_merge_contiguous():
    a = make("R", [(-0.10, 51.50), (-0.099, 51.50)])
    b = make("R", [(-0.0991, 51.50), (-0.098, 51.50)])
    water.merge_by_name([a, b])


def test_scenario_merge_distant():
    a = make("R", [(-0.10, 51.50), (-0.099, 51.50)])
    b = make("R", [(-0.05, 51.50), (-0.049, 51.50)])
    water.merge_by_name([a, b])


def test_scenario_merge_different_rivers():
    a = make("A", [(-0.10, 51.50), (-0.099, 51.50)])
    b = make("B", [(-0.0991, 51.50), (-0.098, 51.50)])
    water.merge_by_name([a, b])


def test_scenario_merge_anonymous():
    a = Feature(101, "way", None, "river", {}, [(-0.10, 51.50), (-0.099, 51.50)], False)
    b = Feature(102, "way", None, "river", {}, [(-0.0991, 51.50), (-0.098, 51.50)], False)
    water.merge_by_name([a, b])


# --- REQ-0002: водные врата ---

def _grid(z):
    from affine import Affine
    from geosite.dem import DemGrid

    n = z.shape[0]
    res = 50.0
    return DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)


def test_scenario_mouth_v_valley():
    n = 141
    xs = (np.arange(n) + 0.5) * 50.0 - n * 25.0
    xx, yy = np.meshgrid(xs, xs)
    z = 100.0 + np.abs(xx) * math.tan(math.radians(30.0))
    g = _grid(z)
    water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                       np.array([n * 25.0, n * 25.0]))


def test_scenario_mouth_flat():
    n = 141
    g = _grid(np.full((n, n), 100.0))
    water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                       np.array([n * 25.0, n * 25.0]))


# --- REQ-0003: скрытая вода ---

def test_scenario_culvert_by_share():
    coords = [(-0.100 + 0.0005 * i, 51.5004) for i in range(6)]
    buried = water.MergedLine("osm-buried-river", "Buried", "river", coords, 3, False,
                              hidden_share=0.93, tags={"waterway": "river"})
    site = water.to_utm([(-0.100, 51.500)], 32630)[0]
    water.measure_feature(buried, site_xy=site, lat=51.500, lon=-0.100, epsg=32630, grid=None)


def test_scenario_partly_buried():
    coords = [(-0.100 + 0.0005 * i, 51.5004) for i in range(6)]
    mixed = water.MergedLine("osm-mixed-river", "Mixed", "river", coords, 2, False,
                             hidden_share=0.1,
                             tags={"waterway": "river", "tunnel": "culvert"})
    site = water.to_utm([(-0.100, 51.500)], 32630)[0]
    water.measure_feature(mixed, site_xy=site, lat=51.500, lon=-0.100, epsg=32630, grid=None)


def test_scenario_tidal_tag():
    piece = make("Т", [(-0.100, 51.500), (-0.097, 51.500)],
                 tags={"waterway": "river", "tidal": "yes"})
    merged = water.merge_by_name([piece], near=(51.50, -0.10))
    site = water.to_utm([(-0.10, 51.50)], 32630)[0]
    water.measure_feature(merged[0], site_xy=site, lat=51.50, lon=-0.10, epsg=32630, grid=None)


# --- REQ-0004: петля ---

def _ring_with_neck(radius_m=1200.0, neck_m=250.0, step_deg=6.0):
    pts = []
    angle = 0.0
    while angle <= 360.0:
        a = math.radians(angle)
        pts.append((radius_m * math.sin(a), radius_m * (1 - math.cos(a))))
        angle += step_deg
    pts.append((neck_m / 2, -neck_m / 2))
    return np.array(pts)


def test_scenario_loop_ring_inside():
    ring = _ring_with_neck()
    water._detect_loop(ring - np.array([0.0, 1200.0]))


def test_scenario_loop_ring_outside():
    ring = _ring_with_neck()
    water._detect_loop(ring - np.array([0.0, -600.0]))


def test_scenario_loop_straight():
    pts = np.array([[x, 0.0] for x in range(0, 10000, 100)])
    water._detect_loop(pts)


def test_scenario_loop_far():
    ring = _ring_with_neck() + np.array([40000.0, 0.0])
    straight = np.array([[x, 0.0] for x in np.arange(-20000.0, 20001.0, 100.0)])
    water._detect_loop(np.vstack([straight, ring]), near_site_m=3000.0)


# --- REQ-0011: уверенность петли ---

def test_scenario_loop_conf_threshold():
    water.loop_confidence(3.05, 181.0, 0.06)


def test_scenario_loop_conf_spacious():
    water.loop_confidence(6.0, 270.0, 0.20)


# --- REQ-0005: слияния ---

def test_scenario_confluence_cross():
    a = make("A", [(-0.10, 51.50), (-0.095, 51.50)], osm_id=11)
    b = make("B", [(-0.0975, 51.495), (-0.0975, 51.505)], osm_id=22)
    site = water.to_utm([(-0.0975, 51.50)], 32630)[0]
    water.find_confluences([a, b], site_xy=site, epsg=32630, radius_m=5000)


def test_scenario_confluence_same_river():
    def seg(lon0, lon1, lat, n=5):
        return [(lon0 + (lon1 - lon0) * k / (n - 1), lat) for k in range(n)]

    north = make("R", seg(0.0000, 0.0100, 51.002))
    south = make("R", seg(0.0000, 0.0100, 50.998))
    north.uid, south.uid = "r-n", "r-s"
    north.key = south.key = "osm-r-river"
    water.find_confluences([north, south], site_xy=np.array([0.0, 0.0]), epsg=32630,
                           radius_m=8000)


def test_scenario_confluence_zigzag():
    a = make("C", [(-0.110, 51.500), (-0.090, 51.500)], osm_id=31)
    b = make("D", [(-0.1000, 51.495), (-0.1000, 51.505)], osm_id=32)
    site = water.to_utm([(-0.10, 51.50)], 32630)[0]
    water.find_confluences([a, b], site_xy=site, epsg=32630, radius_m=5000)


# --- REQ-0006: одна запись на имя ---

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
    water._one_entry_per_name([m_stub, m_main], site_xy=site, epsg=32630)


# --- REQ-0007: приливность ---

def _osm_way(osm_id, name, points, tidal=False):
    tags = {"name": name, "waterway": "river"}
    if tidal:
        tags["tidal"] = "yes"
    return {"type": "way", "id": osm_id, "tags": tags,
            "geometry": [{"lat": la, "lon": lo} for la, lo in points]}


def test_scenario_tidal_no_wide_payload(tmp_path, monkeypatch):
    monkeypatch.setattr(water, "CACHE_DIR", tmp_path / "cache")
    limit = (51.431, -0.308)
    site = (51.5138, -0.0984)
    between = [(limit[0] + (site[0] - limit[0]) * k / 6, limit[1] + (site[1] - limit[1]) * k / 6)
               for k in range(1, 6)]
    narrow = {"elements": [_osm_way(1, "River Thames", between[3:] + [site])]}
    water.measure_water(51.5138, -0.0984, epsg=32630, grid=None,
                        site_xy=water.to_utm([(site[1], site[0])], 32630)[0],
                        payload=narrow, allow_network=False)


def test_scenario_tidal_with_wide_payload(tmp_path, monkeypatch):
    monkeypatch.setattr(water, "CACHE_DIR", tmp_path / "cache")
    limit = (51.431, -0.308)
    site = (51.5138, -0.0984)
    between = [(limit[0] + (site[0] - limit[0]) * k / 6, limit[1] + (site[1] - limit[1]) * k / 6)
               for k in range(1, 6)]
    narrow = {"elements": [_osm_way(1, "River Thames", between[3:] + [site])]}
    wide = {"elements": [_osm_way(1, "River Thames", [limit] + between + [site])]}
    wide_path = tmp_path / "water-wide.json.gz"
    wide_path.write_bytes(gzip.compress(json.dumps(wide).encode("utf-8")))
    water.measure_water(51.5138, -0.0984, epsg=32630, grid=None,
                        site_xy=water.to_utm([(site[1], site[0])], 32630)[0],
                        payload=narrow, allow_network=False, wide_payload=wide)


# --- REQ-0008: HydroRIVERS ---

def _metric(name, kind, nearest_m, coords):
    return water.WaterMetrics(
        id=f"osm-{name}", name=name, kind=kind, order=None, nearest_m=nearest_m,
        in_mountain=None, out_mountain=None, bend=None, bend_kind=None,
        curvature_radius_m=None, straight_at_site=False, confluences=[], water_mouth=None,
        outflow_visible=None, flow_dem_dir=None, flow_osm_dir=None, flow_agree=None,
        flow_chosen=None, flow_rule=None, flow_confidence=None, dem_slope_m_per_km=None,
        dem_slope_snr=None, dem_reason=None, tidal=None, tidal_source=None, source="osm",
        coords=coords)


def test_scenario_hydro_agree():
    points = [(-0.100, 51.500), (-0.095, 51.500), (-0.090, 51.500)]
    reach = {"order": 5, "discharge_m3s": 89.9, "distance_m": 300.0, "_points": points,
             "scenario": "agree"}
    along = _metric("Thames", "river", 460.0, [(-0.100, 51.5002), (-0.095, 51.5002),
                                              (-0.090, 51.5002)])
    aside = _metric("Fleet", "river", 404.0, [(-0.100, 51.509), (-0.095, 51.509)])
    dock = _metric("Dock", "dock", 200.0, [(-0.100, 51.5002), (-0.095, 51.5002)])
    hydro.assign([aside, along, dock], reach)


def test_scenario_hydro_disagree():
    reach = {"order": 5, "discharge_m3s": 89.9, "distance_m": 1500.0, "scenario": "disagree",
             "_points": [(-0.100, 51.520), (-0.090, 51.520)]}
    far = _metric("Fleet", "river", 300.0, [(-0.100, 51.500), (-0.090, 51.500)])
    hydro.assign([far], reach)


def test_scenario_hydro_no_source():
    metric = _metric("Thames", "river", 400.0, [(-0.1, 51.5), (-0.09, 51.5)])
    hydro.assign([metric], None)


# --- REQ-0009: окно склейки ---

def test_scenario_clip_near():
    pts = np.array([[x, 0.0] for x in np.arange(-20000.0, 20001.0, 500.0)])
    water.clip_near(pts, 12000.0)


def test_scenario_clip_runs():
    pts = np.array([[0.0, 0.0], [5000.0, 0.0], [20000.0, 0.0], [25000.0, 0.0]])
    water.clip_runs_near(pts, 12000.0)


# --- REQ-0010: обрезка пакета ---

class _Obj:
    def __init__(self, oid, kind, nearest_m, geom="line", confluences=None,
                 in_mountain=None, hidden_share=None):
        self.id = oid
        self.kind = kind
        self.nearest_m = nearest_m
        self.geom = geom
        self.confluences = confluences or []
        self.in_mountain = in_mountain
        self.hidden_share = hidden_share


def test_scenario_trim():
    objects = [
        _Obj("near-river", "river", 500.0, in_mountain="子"),
        _Obj("far-river", "river", 3500.0, in_mountain="午"),
        _Obj("near-lake", "lake", 800.0, geom="area"),
        _Obj("far-lake", "lake", 1800.0, geom="area"),
        _Obj("far-dock", "dock", 1800.0, geom="area"),
        _Obj("far-with-confluence", "river", 6000.0, in_mountain="卯",
             confluences=[{"with": "x", "dist_m": 1.0}]),
    ]
    pack.trim_water(objects)


def test_scenario_summary():
    objects = [
        _Obj("near-river", "river", 500.0, in_mountain="子"),
        _Obj("far-river", "river", 3500.0, in_mountain="午"),
        _Obj("near-lake", "lake", 800.0, geom="area"),
    ]
    kept = pack.trim_water(objects)
    pack.water_summary(objects, kept)

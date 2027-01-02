"""Свои входы: только вызывают код, без assert. Лог снимается во время прогона.

Все сценарии маленькие и локальные: сборка одного отношения (не всей фикстуры),
синтетические сетки и короткие ломаные. Ничего квадратичного по городу.
"""
from __future__ import annotations

import gzip
import json
import math
from pathlib import Path

import numpy as np
import pytest

from geosite import calibrate, water

GOLDEN = Path(__file__).parent / "golden"
LONDON = GOLDEN / "london-city" / "fixtures" / "osm-water.json.gz"


def _site():
    from pyproj import Transformer
    lat, lon = 51.5138, -0.0984
    x0, y0 = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True).transform(lon, lat)
    return lat, lon, np.array([x0, y0])


def _payload():
    raw = Path(LONDON).read_bytes()
    if raw[:2] == b"\x1f\x8b":
        raw = gzip.decompress(raw)
    return json.loads(raw.decode("utf-8"))


def _thames_relation():
    """Отношение-берег Темзы из фикстуры: natural=water, water=river, много членов."""
    payload = _payload()
    best = None
    for el in payload.get("elements", []):
        if el.get("type") != "relation":
            continue
        members = el.get("members") or []
        tags = el.get("tags") or {}
        if len(members) >= 20 and (tags.get("water") == "river" or tags.get("waterway")):
            if best is None or len(members) > len(best.get("members") or []):
                best = el
    return best


def test_scenario_assemble_thames_relation():
    """REQ-0001: сборка мультиполигона берега Темзы — без обрезки лимитом."""
    lat, lon, _ = _site()
    el = _thames_relation()
    if el is None:  # фикстура без отношений — сценарий не о ней
        return
    water._assemble_relation(el, lat=lat, lon=lon, radius_m=8000.0)


def test_scenario_calibrate_choices():
    """REQ-0004: правило выбора water_share на характерных парах."""
    cases = [
        (0.0788, 0.0692),   # лондонское кольцо: OSM видит — остаётся OSM
        (0.0000, 0.1000),   # OSM слеп: заменяет снимок
        (0.0010, 0.1000),   # osm < четверти wc при wc >= 1%: заменяет
        (0.0300, 0.1000),   # osm > четверти wc: остаётся OSM
        (0.0040, 0.0200),   # osm < 0.5%: заменяет
        (0.1939, 0.0420),   # кингстонский клин 未: wc сильно больше
    ]
    for osm, wc in cases:
        calibrate.choose(osm, wc, reason=None)


def _grid(data, res=50.0):
    from affine import Affine
    from geosite.dem import DemGrid
    n = data.shape[0]
    return DemGrid(data, Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)


def test_scenario_water_mouth_synthetic_grid():
    """REQ-0002/0003: врата на синтетических сетках — плоскость и клин с бортами."""
    n, res = 400, 50.0
    flat = np.zeros((n, n), dtype="float32")
    water._water_mouth(_grid(flat), np.array([2000.0, 0.0]), np.array([0.0, 0.0]),
                       np.array([0.0, 0.0]))
    yy, xx = np.mgrid[0:n, 0:n]
    dist = np.abs(xx * res - n * res / 2.0)
    ramp = np.where(dist > 600.0, (dist - 600.0) * 0.08, 0.0).astype("float32")
    water._water_mouth(_grid(ramp), np.array([2000.0, 0.0]), np.array([0.0, 0.0]),
                       np.array([0.0, 0.0]))


def test_scenario_loop_synthetic():
    """REQ-0007: настоящая петля — окружность радиуса 800 м (240 точек)."""
    n = 240
    r = 800.0
    pts = np.array([(r * math.sin(2 * math.pi * i / n), r * math.cos(2 * math.pi * i / n))
                    for i in range(n)])
    water._detect_loop(pts)


def test_scenario_loop_shallow_bend_not_loop():
    """REQ-0007: дуга 90° — поворот < 180°, петлёй быть не должно."""
    n = 100
    r = 3000.0
    pts = np.array([(r * math.sin(math.pi * 0.25 + (math.pi * 0.5) * i / (n - 1)),
                     r * math.cos(math.pi * 0.25 + (math.pi * 0.5) * i / (n - 1)) + 2 * r)
                    for i in range(n)])
    water._detect_loop(pts)


def test_scenario_same_mountain_reasons():
    """REQ-0005/0006: причины I-07b — петля, короткий кусок, вне круга, скрытая вода."""
    from geosite.water import Feature, measure_feature
    lat, lon, site_xy = _site()
    m_per_deg = 111320.0

    def run(coords, tags, hidden_share=None):
        f = Feature(1, "way", "T", "stream", tags, coords, False, "line",
                    hidden_share=hidden_share)
        return measure_feature(f, site_xy=site_xy, lat=lat, lon=lon, crs=32630, grid=None)

    # петля: окружность радиуса 1500 м вокруг участка (120 точек)
    n = 120
    r = 1500.0
    ring = [(lon + r * math.sin(2 * math.pi * i / n) / m_per_deg,
             lat + r * math.cos(2 * math.pi * i / n) / m_per_deg) for i in range(n + 1)]
    run(ring, {"waterway": "stream", "name": "T"})

    # короткий кусок: 300 м внутри круга 2 км
    short = [(lon, lat), (lon + 300.0 / m_per_deg, lat)]
    run(short, {"waterway": "stream", "name": "T"})

    # вне круга выборки: луч по азимуту 100° на расстояниях 2.1–3.0 км от участка
    az = math.radians(100.0)
    far = [(lon + 2100.0 * math.sin(az) / m_per_deg, lat + 2100.0 * math.cos(az) / m_per_deg),
           (lon + 3000.0 * math.sin(az) / m_per_deg, lat + 3000.0 * math.cos(az) / m_per_deg)]
    run(far, {"waterway": "stream", "name": "T"})

    # скрытая вода: труба, совпадение гор — причины быть не должно
    run(short, {"waterway": "stream", "name": "T"}, hidden_share=0.95)


def test_scenario_merge_tags_nearest():
    """REQ-0011: теги склейки — у ближайшего куска (приливной у участка, без тега вдали)."""
    lat, lon = 51.5138, -0.0984
    near_piece = [(lon - 0.002, lat), (lon + 0.002, lat)]
    far_piece = [(lon + 0.02, lat + 0.01), (lon + 0.03, lat + 0.01)]
    feats = [
        water.Feature(1, "way", "R", "river", {"name": "R", "tidal": "yes"}, near_piece, False, "line"),
        water.Feature(2, "way", "R", "river", {"name": "R"}, far_piece, False, "line"),
    ]
    water.merge_by_name(feats, near=(lat, lon))


def test_scenario_empty_then_full_mirror(monkeypatch, tmp_path):
    """REQ-0008: первое зеркало даёт пусто, второе — воду; пустое не кешируется."""
    calls = {"n": 0}

    def fake_urlopen(req, timeout=0):
        calls["n"] += 1

        class R:
            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

            def read(self):
                if calls["n"] % 2 == 1:
                    return json.dumps({"elements": []}).encode()
                return json.dumps({"elements": [
                    {"type": "way", "id": 7, "tags": {"waterway": "river", "name": "X"},
                     "geometry": [{"lat": 51.5, "lon": -0.1}, {"lat": 51.51, "lon": -0.1}]}]}).encode()
        return R()

    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)
    monkeypatch.setattr(water, "MIRRORS", ["https://m1", "https://m2", "https://m3"])
    monkeypatch.setattr(water, "CACHE_DIR", tmp_path / "cache")
    water._ask("(query)")


def test_scenario_one_entry_per_name():
    """REQ-0012: длинное русло против короткого обрывка у участка."""
    lat, lon, site_xy = _site()
    long_line = [(lon - 0.01, lat), (lon + 0.01, lat)]
    stub = [(lon - 0.0005, lat), (lon + 0.0005, lat)]
    feats = [
        water.Feature(11, "way", "Long", "river", {"name": "Long"}, long_line, False, "line"),
        water.Feature(12, "way", "Long", "river", {"name": "Long"}, stub, False, "line"),
    ]
    merged = water.merge_by_name(feats, near=(lat, lon))
    metrics = [water.measure_feature(m, site_xy=site_xy, lat=lat, lon=lon, crs=32630, grid=None)
               for m in merged]
    metrics = [m for m in metrics if m]
    water._one_entry_per_name(metrics, site_xy=site_xy, crs=32630, radius_m=8000.0)


def test_scenario_confluences_and_links_small():
    """REQ-0009/0013: слияния и входы в водоёмы на маленьком синтетическом наборе."""
    lat, lon, site_xy = _site()
    m_per_deg = 111320.0
    # два русла, пересекающиеся у участка
    river_a = [(lon - 0.01, lat), (lon + 0.01, lat)]
    river_b = [(lon, lat - 0.01), (lon, lat + 0.01)]
    # контур водоёма (пруд) — участником слияния быть не должен
    pond = [(lon + 0.03 + 0.002 * math.cos(2 * math.pi * i / 24),
             lat + 0.002 * math.sin(2 * math.pi * i / 24)) for i in range(24 + 1)]
    feats = [
        water.Feature(1, "way", "A", "river", {"name": "A", "waterway": "river"}, river_a, False, "line"),
        water.Feature(2, "way", "B", "stream", {"name": "B", "waterway": "stream"}, river_b, False, "line"),
        water.Feature(3, "way", "P", "lake", {"name": "P", "natural": "water"}, pond, True, "area"),
    ]
    water.find_confluences(feats, site_xy=site_xy, crs=32630, radius_m=8000.0)
    water.find_waterbody_links(feats, site_xy=site_xy, crs=32630, radius_m=8000.0)


def test_scenario_tidal_by_reach():
    """REQ-0010: граница прилива по положению вдоль русла (синтетика Теддингтона)."""
    from geosite.water import Feature, measure_feature
    lat, lon, site_xy = _site()
    limit = (51.431, -0.308)                       # Teddington Lock из tidal_limits.json
    site = (lat, lon)
    between = [(limit[0] + (site[0] - limit[0]) * k / 6, limit[1] + (site[1] - limit[1]) * k / 6)
               for k in range(1, 6)]
    narrow = {"elements": [
        {"type": "way", "id": 1, "tags": {"name": "River Thames", "waterway": "river"},
         "geometry": [{"lat": la, "lon": lo} for la, lo in between[3:] + [site]]}]}
    wide = {"elements": [
        {"type": "way", "id": 1, "tags": {"name": "River Thames", "waterway": "river"},
         "geometry": [{"lat": la, "lon": lo} for la, lo in [limit] + between + [site]]}]}

    def measure(payload):
        metrics = []
        for feat in water.parse_features(payload):
            m = water.measure_feature(feat, site_xy=site_xy, lat=lat, lon=lon,
                                      crs=32630, grid=None)
            if m:
                metrics.append(m)
        return metrics

    metrics = measure(narrow)
    water._resolve_tidal_by_reach(metrics, lat, lon, crs=32630, site_xy=site_xy,
                                  radius_m=8000, wide_payload=wide, allow_network=False)
    # и без широкой выгрузки: причина, а не догадка
    metrics2 = measure(narrow)
    water._resolve_tidal_by_reach(metrics2, lat, lon, crs=32630, site_xy=site_xy,
                                  radius_m=8000, wide_payload=None, allow_network=False)

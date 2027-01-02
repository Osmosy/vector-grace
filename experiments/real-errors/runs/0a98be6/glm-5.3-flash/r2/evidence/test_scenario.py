"""Сценарные вызовы: только вызывают код, без assert.

Сценарий ставится первым (имя файла начинается с "a_"), чтобы его записи попали
в журнал до лимита событий.
"""

import gzip
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from geosite import cli, geo, hydro, water

GOLDEN = Path(__file__).parent / "golden"
LONDON = GOLDEN / "london-city"


def _site_xy(lat=51.5138, lon=-0.0984, epsg=32630):
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    return np.array(tr.transform(lon, lat))


def _load(name):
    path = LONDON / "fixtures" / name
    raw = path.read_bytes()
    if raw[:2] == b"\x1f\x8b":
        raw = gzip.decompress(raw)
    return json.loads(raw.decode("utf-8"))


def test_a_scenario_axis_model():
    """Ось по модели: гора-максимум + 180°; пустые кольца → None."""
    def measured_with_hill(mountain):
        sectors = []
        for name in geo.MOUNTAINS:
            rings = [{"max_rel_elev_m": 120.0 if name == mountain else 5.0}] * 3
            sectors.append({"mountain": name, "rings": rings})
        return {"sectors": sectors}

    def measured_empty():
        sectors = [{"mountain": name, "rings": [{"void_share": 1.0}]}
                   for name in geo.MOUNTAINS]
        return {"sectors": sectors}

    cli._model_facing(measured_with_hill("午"))
    cli._model_facing(measured_empty())


def test_a_scenario_load_osm_reject():
    """Файл без elements отвергается."""
    from probe import emit
    import tempfile
    tmp = Path(tempfile.mkdtemp()) / "bad.json"
    tmp.write_text('{"nope": 1}', encoding="utf-8")
    try:
        cli._load_osm_file(str(tmp))
        emit("OFFLINE.REJECT", req=["REQ-0011"], detail={
            "rejected": False, "mentions_elements": False})
    except SystemExit as exc:
        emit("OFFLINE.REJECT", req=["REQ-0011"], detail={
            "rejected": True, "mentions_elements": "elements" in str(exc)})


def test_a_scenario_load_gzip():
    """gzip по магии файла читается."""
    cli._load_osm_file(str(LONDON / "fixtures" / "osm-water.json.gz"))


def test_a_scenario_offline_no_fetch(monkeypatch, tmp_path):
    """Сборка воды из payload: fetch_raw не вызывается (нет обращений к кешу и сети)."""
    from probe import emit

    calls = {"n": 0}

    def boom(*a, **k):
        calls["n"] += 1
        return {"elements": []}

    monkeypatch.setattr(water, "fetch_raw", boom)
    monkeypatch.setattr(water, "CACHE_DIR", tmp_path / "cache")
    monkeypatch.setenv("GEOSITE_OFFLINE", "1")

    lat, lon = 51.5138, -0.0984
    payload = _load("osm-water.json.gz")
    x0, y0 = _site_xy()
    measured = {"x0": float(x0), "y0": float(y0), "grid_macro": None}
    cli._measure_water(SimpleNamespace(lat=lat, lon=lon, precision="district"),
                       measured, 32630, payload=payload,
                       args=SimpleNamespace(offline=True))
    emit("OFFLINE.NO_FETCH", req=["REQ-0011"], detail={"fetch_calls": calls["n"]})


def test_a_scenario_hydro_assign():
    """HydroRIVERS: порядок — вдоль участка; доки — нет; расхождение — отказ."""
    from geosite.water import WaterMetrics

    def metric(name, kind, nearest_m, coords):
        return WaterMetrics(
            id=f"osm-{name}", name=name, kind=kind, order=None, nearest_m=nearest_m,
            in_mountain=None, out_mountain=None, bend=None, bend_kind=None,
            curvature_radius_m=None, straight_at_site=False, confluences=[],
            water_mouth=None, outflow_visible=None, flow_dem_dir=None,
            flow_osm_dir=None, flow_agree=None, flow_chosen=None, flow_rule=None,
            flow_confidence=None, dem_slope_m_per_km=None, dem_slope_snr=None,
            dem_reason=None, tidal=None, tidal_source=None, source="osm",
            coords=coords)

    points = [(-0.100, 51.500), (-0.095, 51.500), (-0.090, 51.500)]
    reach = {"order": 5, "discharge_m3s": 89.9, "distance_m": 300.0, "_points": points}
    along = metric("Thames", "river", 460.0,
                   [(-0.100, 51.5002), (-0.095, 51.5002), (-0.090, 51.5002)])
    aside = metric("Fleet", "river", 404.0, [(-0.100, 51.509), (-0.095, 51.509)])
    dock = metric("Dock", "dock", 200.0, [(-0.100, 51.5002), (-0.095, 51.5002)])
    hydro.assign([aside, along, dock], reach)

    reach2 = {"order": 5, "discharge_m3s": 89.9, "distance_m": 1500.0,
              "_points": [(-0.100, 51.520), (-0.090, 51.520)]}
    far = metric("Fleet", "river", 300.0, [(-0.100, 51.500), (-0.090, 51.500)])
    hydro.assign([far], reach2)


def test_a_scenario_water_mouth_synthetic():
    """Водные врата на синтетической сетке: формула, flat_valley, capped."""
    from affine import Affine
    from geosite.dem import DemGrid

    n, res = 201, 50.0
    yy, xx = np.mgrid[0:n, 0:n]
    # долина: борт-стена справа (x > 120 клеток — подъём 40 м), слева — предел
    data = np.where(xx > 120, 40.0, 0.0).astype("float32")
    g = DemGrid(data, Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)

    exit_pt = np.array([150.0 * res, 100.0 * res])
    flow_pt = np.array([100.0 * res, 100.0 * res])
    site_xy = np.array([100.0 * res, 100.0 * res])
    water._water_mouth(g, exit_pt, flow_pt, site_xy, offset_deg=0.0)

    # плоская котловина: обе стороны упёрлись в предел
    flat = DemGrid(np.zeros((n, n), dtype="float32"),
                   Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    water._water_mouth(flat, exit_pt, flow_pt, site_xy, offset_deg=0.0)


def test_a_scenario_line_of_sight_synthetic():
    """Видимость на синтетическом рельефе: стена закрывает, низина — видна."""
    from affine import Affine
    from geosite.dem import DemGrid

    n, res = 201, 50.0
    yy, xx = np.mgrid[0:n, 0:n]
    wall = np.where(xx == 100, 30.0, 0.0).astype("float32")
    g = DemGrid(wall, Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    start = np.array([90.0 * res, 100.0 * res])
    end = np.array([110.0 * res, 100.0 * res])
    water._line_of_sight(g, start, end)

    plain = DemGrid(np.zeros((n, n), dtype="float32"),
                    Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    water._line_of_sight(plain, start, end)


def test_a_scenario_detect_loop_synthetic():
    """Петля на синтетической петле русла: пороги и уверенность."""
    import math
    # петля радиусом 600 м с центром в 2 км к востоку от начала координат
    cx, cy = 2000.0, 0.0
    r = 600.0
    pts = []
    for k in range(0, 121):
        ang = 2.0 * math.pi * k / 120.0
        pts.append((cx + r * math.sin(ang), cy + r * math.cos(ang)))
    water._detect_loop(np.array(pts), offset_deg=0.0)


def test_a_scenario_measure_water_london():
    """Полный замер воды Лондона на фикстуре: проферы на measure_water снимают
    поля водоёмов, петли, приливность, слияния, скрытую воду, одну запись."""
    lat, lon = 51.5138, -0.0984
    epsg = 32630
    site_xy = _site_xy(lat, lon, epsg)
    payload = _load("osm-water.json.gz")
    wide = None
    wpath = LONDON / "fixtures" / "osm-water-wide.json.gz"
    if wpath.exists():
        wide = _load("osm-water-wide.json.gz")
    coast = None
    cpath = LONDON / "fixtures" / "coast.json.gz"
    if cpath.exists():
        coast = _load("coast.json.gz")
    water.measure_water(lat, lon, crs=epsg, grid=None, site_xy=site_xy,
                        payload=payload, radius_m=8000, wide_payload=wide,
                        coast_payload=coast, allow_network=False)


def test_a_scenario_measure_water_with_dem():
    """Замер воды с DEM: водные врата и видимость ухода воды."""
    dem_path = LONDON / "fixtures" / "dem.tif"
    if not dem_path.exists():
        pytest.skip("нет dem.tif")
    from geosite import terrain
    lat, lon = 51.5138, -0.0984
    epsg = 32630
    site_xy = _site_xy(lat, lon, epsg)
    measured = terrain.measure_site(lat, lon, crs=epsg, resolution_m=90.0,
                                    macro_km=20.0, facing_deg=None,
                                    dem_path=dem_path)
    payload = _load("osm-water.json.gz")
    water.measure_water(lat, lon, crs=epsg, grid=measured.get("grid_macro"),
                        site_xy=site_xy, payload=payload, radius_m=8000,
                        allow_network=False)


def test_a_scenario_sector_water_share():
    """Доля воды по секторам на фикстуре Лондона: по полигонам, в [0,1]."""
    from geosite import water_pack
    lat, lon = 51.5138, -0.0984
    epsg = 32630
    site_xy = _site_xy(lat, lon, epsg)
    payload = _load("osm-water.json.gz")
    features = water.parse_features(payload, lat=lat, lon=lon, radius_m=8000.0)
    water_pack.sector_water_share(features, crs=epsg, site_xy=site_xy,
                                  lat=lat, lon=lon, ring_m=(500.0, 2000.0))
    water_pack.sector_water_share(features, crs=epsg, site_xy=site_xy,
                                  lat=lat, lon=lon, ring_m=(2000.0, 8000.0))

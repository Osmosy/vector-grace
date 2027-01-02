"""Свои входы для проферов: только вызовы кода, без assert."""

from __future__ import annotations

import gzip
import json
from types import SimpleNamespace

import numpy as np
from affine import Affine
from pyproj import Transformer

from geosite import cli, climate, geo, sea, terrain


def test_scenario_sea_rules():
    # C1: берег в кольце
    sea.detect(water=[], coast_m=1500.0)
    # C2: только широкий берег
    sea.detect(water=[], coast_m=12000.0, coast_wide_m=12000.0)
    # C3: снимок против молчащего OSM + предупреждение
    s = sea.detect(water=[], coast_m=None, gsw_share=0.62)
    sea.conflict_warning(s)
    # C4: ничего и снимок ниже порога
    sea.detect(water=[], coast_m=None, wc_share=0.04, gsw_share=0.03)
    sea.detect(water=[{"kind": "river", "name": "Нил", "nearest_m": 300.0}],
               coast_m=None, wc_share=0.04, gsw_share=0.03)
    # C5: приливная вода без берега рядом
    sea.detect(water=[{"kind": "river", "name": "Темза", "nearest_m": 400.0, "tidal": True}],
               coast_m=None)
    # C6: полигон залива как единственный признак OSM
    sea.detect(water=[{"kind": "sea", "name": "Port Jackson", "nearest_m": 666.5,
                       "area_m2": 1e7, "tags": {"natural": "bay"}}],
               coast_m=None, wc_share=0.35)
    # REQ-0002: present=true, признак дальше 2 км
    sea.detect(water=[], coast_m=1500.0, radius_km=8.0)


def test_scenario_grid_and_convergence():
    geo.grid_crs(-33.85, 151.21, 8.0)
    geo.grid_crs(-18.14, 178.44, 60.0)
    geo.grid_crs(51.5138, -0.0984, 8.0)
    geo.grid_crs(85.0, 20.0, 8.0)
    geo.grid_crs(-81.0, 0.0, 8.0)
    geo.grid_crs(70.0, 20.0, 8.0)
    geo.grid_crs(-18.0, 179.99, 8.0)
    geo.convergence_deg(51.5138, -0.0984, 32630)
    geo.convergence_deg(51.5138, -0.0984,
                        geo.AEQD.format(lat=51.5138, lon=-0.0984))


def test_scenario_declination():
    climate.declination(84.0, -120.0, year=2026.5)
    climate.declination(51.5, -0.1, year=2026.5)


def test_scenario_model_facing():
    sectors_hill = [{"mountain": name,
                     "rings": [{"max_rel_elev_m": 120.0 if name == "午" else 5.0}] * 3}
                    for name in geo.MOUNTAINS]
    cli._model_facing({"sectors": sectors_hill})
    sectors_void = [{"mountain": name, "rings": [{"max_rel_elev_m": None}] * 3}
                    for name in geo.MOUNTAINS]
    cli._model_facing({"sectors": sectors_void})


def test_scenario_load_osm(tmp_path):
    data = {"elements": [{"type": "node", "id": 1}, {"type": "node", "id": 2}]}
    gz = tmp_path / "osm.json.gz"
    gz.write_bytes(gzip.compress(json.dumps(data).encode("utf-8")))
    cli._load_osm_file(str(gz))
    plain = tmp_path / "osm.json"
    plain.write_text(json.dumps(data), encoding="utf-8")
    cli._load_osm_file(str(plain))


def _london_xy():
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    x0, y0 = tr.transform(-0.0984, 51.5138)
    return {"x0": x0, "y0": y0}


def _osm_way(osm_id, name, points, tidal=False):
    tags = {"name": name, "waterway": "river"}
    if tidal:
        tags["tidal"] = "yes"
    return {"type": "way", "id": osm_id, "tags": tags,
            "geometry": [{"lat": la, "lon": lo} for la, lo in points]}


def test_scenario_tidal_rules(tmp_path, monkeypatch):
    from geosite import water as water_mod
    monkeypatch.setattr(water_mod, "CACHE_DIR", tmp_path / "cache")
    monkeypatch.setenv("GEOSITE_OFFLINE", "1")
    limit = (51.431, -0.308)
    site = (51.5138, -0.0984)
    between = [(limit[0] + (site[0] - limit[0]) * k / 6,
                limit[1] + (site[1] - limit[1]) * k / 6) for k in range(1, 6)]
    narrow = {"elements": [_osm_way(1, "River Thames", between[3:] + [site]),
                           _osm_way(2, "River Lea", [(51.53, -0.05), (51.55, -0.03)])]}
    wide = {"elements": [_osm_way(1, "River Thames", [limit] + between + [site])]}
    wide_path = tmp_path / "water-wide.json.gz"
    wide_path.write_bytes(gzip.compress(json.dumps(wide).encode("utf-8")))

    place = SimpleNamespace(lat=site[0], lon=site[1], precision="point")
    measured = {**_london_xy(), "grid_macro": None}
    cli._measure_water(place, measured, 32630, payload=narrow,
                       args=SimpleNamespace(osm_file_wide=None, offline=True))
    cli._measure_water(place, measured, 32630, payload=narrow,
                       args=SimpleNamespace(osm_file_wide=str(wide_path), offline=True))


def test_scenario_voids():
    from geosite.dem import DemGrid

    def make(values):
        return DemGrid(values.astype("float32"),
                       Affine(100.0, 0.0, -values.shape[1] * 100.0 / 2,
                              0.0, -100.0, values.shape[0] * 100.0 / 2),
                       "EPSG:32630", 100.0)

    data = np.zeros((81, 81), dtype="float32")
    data[:40, :] = np.nan
    g = make(data)
    frame = terrain.polar_frame(g, 0.0, 0.0, offset_deg=0.0)
    terrain.mountain_sectors(g, frame, 0.0)

    full = np.zeros((81, 81), dtype="float32")
    g2 = make(full)
    frame2 = terrain.polar_frame(g2, 0.0, 0.0, offset_deg=0.0)
    terrain.mountain_sectors(g2, frame2, 0.0)

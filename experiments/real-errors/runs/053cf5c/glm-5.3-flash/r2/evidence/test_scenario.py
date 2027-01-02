"""Свои входы: только вызовы кода, без assert. Лог снимает probe."""

from __future__ import annotations

import gzip
import json
from pathlib import Path

from pyproj import Transformer

from geosite import cli, sea


def test_scenario_sea_harbour_and_bay():
    """REQ-0001#C1: в кольце и гавань, и залив — вид моря по старшинству из docs/calc/sea.md."""
    sea.detect(
        water=[
            {"kind": "sea", "name": "Sydney Harbour", "nearest_m": 700.0,
             "tags": {"water": "harbour"}},
            {"kind": "sea", "name": "Port Jackson", "nearest_m": 700.0,
             "tags": {"natural": "bay"}},
        ],
        coast_m=None, wc_share=0.35,
    )


def test_scenario_sea_bay_polygon_only():
    """REQ-0001#C2: залив-полигон без берега, без прилива и без снимка — правило 1 docs/calc/sea.md."""
    sea.detect(
        water=[{"kind": "sea", "name": "Inner Bay", "nearest_m": 500.0,
                "tags": {"natural": "bay"}}],
        coast_m=None, wc_share=None, gsw_share=None,
    )


def test_scenario_model_facing_south_hill():
    """REQ-0002#C1: возвышенность в горе на юге — фасад строго противоположен."""
    from geosite import geo

    sectors = []
    for name in geo.MOUNTAINS:
        elev = 120.0 if name == "午" else 5.0
        sectors.append({"mountain": name,
                        "rings": [{"max_rel_elev_m": elev}] * 3})
    cli._model_facing({"sectors": sectors})


def test_scenario_tidal_from_wide_payload(tmp_path):
    """REQ-0004#C1: русло от Теддингтона до участка, приливность по таблице."""
    from types import SimpleNamespace

    from geosite import water as water_mod

    water_mod.CACHE_DIR = tmp_path / "cache"
    limit = (51.431, -0.308)
    site = (51.5138, -0.0984)
    between = [(limit[0] + (site[0] - limit[0]) * k / 6,
                limit[1] + (site[1] - limit[1]) * k / 6) for k in range(1, 6)]
    narrow = {"elements": [{
        "type": "way", "id": 1,
        "tags": {"name": "River Thames", "waterway": "river"},
        "geometry": [{"lat": la, "lon": lo} for la, lo in between[3:] + [site]],
    }]}
    wide = {"elements": [{
        "type": "way", "id": 1,
        "tags": {"name": "River Thames", "waterway": "river"},
        "geometry": [{"lat": la, "lon": lo} for la, lo in [limit] + between + [site]],
    }]}
    wide_path = tmp_path / "water-wide.json.gz"
    wide_path.write_bytes(gzip.compress(json.dumps(wide).encode("utf-8")))

    x0, y0 = Transformer.from_crs("EPSG:4326", "EPSG:32630",
                                  always_xy=True).transform(site[1], site[0])
    measured = {"x0": x0, "y0": y0, "grid_macro": None}
    cli._measure_water(type("R", (), {"lat": site[0], "lon": site[1]})(), measured, 32630,
                       payload=narrow,
                       args=SimpleNamespace(osm_file_wide=str(wide_path), offline=True))


def test_scenario_confluences_from_fixture():
    """REQ-0005#C1: слияния на лондонской фикстуре — только между линиями."""
    fixture = Path(__file__).parent / "golden" / "london-city" / "fixtures" / "osm-water.json.gz"
    if not fixture.exists():
        return
    payload = cli._load_osm_file(str(fixture))
    x0, y0 = Transformer.from_crs("EPSG:4326", "EPSG:32630",
                                  always_xy=True).transform(-0.0984, 51.5138)
    measured = {"x0": x0, "y0": y0, "grid_macro": None}
    r = type("R", (), {"lat": 51.5138, "lon": -0.0984})()
    cli._measure_water(r, measured, 32630, payload=payload)


def test_scenario_pack_layer_and_voids(tmp_path):
    """REQ-0003#C1 и REQ-0006#C1: синтетический замер с DTM и пустотами в ближних кольцах."""
    import numpy as np
    from affine import Affine

    from geosite import terrain
    from geosite.dem import DemGrid
    from geosite.pack import build_pack

    n, res = 101, 100.0
    data = np.zeros((n, n), dtype="float32")
    g = DemGrid(data, Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    frame = terrain.polar_frame(g, 5000, 5000)
    sectors = [{"mountain": s.name, "rings": s.rings}
               for s in terrain.mountain_sectors(g, frame, 0.0)]
    # пустоты в ближних кольцах (r_km[1] <= 2 км): 60 % кольца не измерено
    for s in sectors:
        for r in s["rings"]:
            if (r.get("r_km") or [0, 0])[1] <= 2.0:
                r["void_share"] = 0.6
    measured = {
        "elev_m": 0.0, "elev_meso_m": 0.0,
        "sectors": sectors,
        "grid_macro": g, "x0": 5000, "y0": 5000,
        "point": {"slope_deg": 0.0, "aspect_deg": 0.0, "shape": "плоско / уступ", "elev_m": 0.0},
        "four_spirits": {"back": {"rel_elev_m": 0.0, "dist_km": 1.0, "continuity": 0.0},
                          "front": {"rel_elev_m": 0.0, "dist_km": 1.0, "continuity": 0.0},
                          "left": {"rel_elev_m": 0.0, "dist_km": 1.0, "continuity": 0.0},
                          "right": {"rel_elev_m": 0.0, "dist_km": 1.0, "continuity": 0.0},
                          "left_vs_right": 0.0},
        "dragon_vein": {"to_peak": None, "length_km": 0.0, "drop_m": 0.0, "bends": 0,
                        "saddles": 0, "alive": False},
        # DTM подключён: слой рельефа обязан стать dtm
        "dtm_info": {"source": "test-lidar", "name": "тестовый лидар", "resolution_m": 2.0,
                     "vertical_datum": "EGM2008", "scope": "all"},
        "dsm_near_ring": {s["mountain"]: s["rings"][0] for s in sectors},
    }
    build_pack(query={"input": "тест", "kind": "point", "resolved_by": "test", "alternatives": []},
               site={"lat": 0.0, "lon": 0.0, "elev_m": 0.0, "precision": "point", "utm_epsg": 32630},
               orientation={"facing_true_deg": 180.0, "declination_deg": None,
                            "facing_mag_deg": None, "facing_mountain": "午",
                            "sitting_mountain": "子", "source": "user_compass",
                            "confidence": "high", "near_boundary": False},
               chart_year={"value": 2026, "source": "current_year"},
               measured=measured, warnings=[], notes=[], dem_resolution_m=100.0,
               out_dir=tmp_path)

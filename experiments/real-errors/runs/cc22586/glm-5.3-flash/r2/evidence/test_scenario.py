"""Свои входы: только вызывают код, без assert. Лог снимается provers.py."""

import numpy as np

from geosite import validate as V, water
from geosite.water import Feature


def _make(name, coords, kind="river", tags=None, osm_id=1):
    f = Feature(osm_id, "way", name, kind, tags or {}, coords, False)
    f.key = f"osm-{name}-{kind}-{osm_id}"
    return f


def test_scenario_mouth_v_valley():
    from affine import Affine
    from geosite.dem import DemGrid
    n, res = 141, 50.0
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + np.abs(xx) * np.tan(np.radians(30.0))
    g = DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                       np.array([n * res / 2, n * res / 2]))


def test_scenario_mouth_flat():
    from affine import Affine
    from geosite.dem import DemGrid
    n, res = 141, 50.0
    g = DemGrid(np.full((n, n), 100.0, dtype="float32"),
                Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                       np.array([n * res / 2, n * res / 2]))


def test_scenario_mouth_low_slope():
    from affine import Affine
    from geosite.dem import DemGrid
    n, res = 141, 50.0
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + np.abs(xx) * np.tan(np.radians(10.0))
    g = DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                       np.array([n * res / 2, n * res / 2]))


def test_scenario_crossings_long_chord():
    """Прямое русло 8 км, проходит в 500 м от участка: оба конца вне круга 2 км."""
    pts = np.array([[-4000.0, 500.0], [4000.0, 500.0]])
    water._crossings_with_circle(pts, 2000.0)


def test_scenario_measure_river_far_chord():
    """measure_feature на прямом русском 8 км в 500 м от участка (координаты в градусах
    у экватора, epsg=32630)."""
    lat0 = 0.0
    dlat = 500.0 / 111_320.0
    coords = [(-0.036, lat0 + dlat), (0.036, lat0 + dlat)]
    f = _make("Chord", coords, osm_id=900)
    water.measure_feature(f, site_xy=np.array([0.0, 0.0]), lat=lat0, lon=0.0,
                          epsg=32630, grid=None)


def test_scenario_measure_horseshoe_loop():
    """«U»-петля вокруг участка: ветви в 1 км, участок внутри контура, ratio ~5."""
    m_per_deg = 111_320.0
    pts_xy = []
    for y in np.linspace(1000.0, -1000.0, 21):        # левая ветвь сверху вниз
        pts_xy.append((-500.0, y))
    for x in np.linspace(-500.0, 500.0, 11)[1:]:      # дно
        pts_xy.append((x, -1000.0))
    for y in np.linspace(-1000.0, 1000.0, 21)[1:]:    # правая ветвь снизу вверх
        pts_xy.append((500.0, y))
    coords = [(float(x) / m_per_deg, float(y) / m_per_deg) for x, y in pts_xy]
    f = _make("Horseshoe", coords, osm_id=901)
    water.measure_feature(f, site_xy=np.array([0.0, 0.0]), lat=0.0, lon=0.0,
                          epsg=32630, grid=None)


def test_scenario_measure_hidden_no_tide():
    """Скрытая вода (culvert) без тега tidal и без записи в таблице приливов."""
    coords = [(-0.02, 0.0045), (0.02, 0.0045)]
    f = _make("CulvertR", coords, tags={"tunnel": "culvert", "waterway": "river"}, osm_id=902)
    water.measure_feature(f, site_xy=np.array([0.0, 0.0]), lat=0.0, lon=0.0,
                          epsg=32630, grid=None)


def test_scenario_measure_thames_golden():
    """Темза на эталонной фикстуре Лондон-Сити: берём линию, ближайшую к участку,
    как это делает эталонный тест (README: у Сити bend_kind = bend, петли нет)."""
    from pathlib import Path
    import json
    fix = Path(__file__).parent / "golden" / "london-city" / "fixtures" / "osm-water.json"
    if not fix.exists():
        return
    from pyproj import Transformer
    lat, lon = 51.5138, -0.0984
    epsg = 32630
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site_xy = np.array(tr.transform(lon, lat))
    payload = json.loads(fix.read_text(encoding="utf-8"))
    merged = water.merge_by_name(water.parse_features(payload))
    thames = [m for m in merged if m.name and "Thames" in m.name]
    if not thames:
        return
    best = None
    for line in thames:
        pts = water.to_utm(line.coords, epsg) - site_xy
        dist = float(np.hypot(*pts.T).min())
        if best is None or dist < best[0]:
            best = (dist, line)
    water.measure_feature(best[1], site_xy=site_xy, lat=lat, lon=lon, epsg=epsg, grid=None)


def test_scenario_validate_loop_small():
    pack = _base()
    pack["_probe_case"] = "loop_small"
    pack["water"][0]["loop"] = {"gap_m": 1000.0, "along_m": 1500.0, "ratio": 1.5, "site_inside": False}
    V.validate(pack)


def test_scenario_validate_loop_ok():
    pack = _base()
    pack["_probe_case"] = "loop_ok"
    pack["water"][0]["loop"] = {"gap_m": 300.0, "along_m": 2000.0, "ratio": 6.7, "site_inside": True}
    V.validate(pack)


def test_scenario_validate_i04():
    pack = _base()
    pack["_probe_case"] = "i04"
    pack["water"][0]["water_mouth"] = {"mountain": "乙", "closure_index": 0.4,
                                       "width_capped": True, "capped_sides": 2, "width_m": 4000.0}
    V.validate(pack)


def test_scenario_validate_i12():
    pack = _base()
    pack["_probe_case"] = "i12"
    pack["water"][0]["water_mouth"] = {"mountain": "乙", "closure_index": 0.0,
                                       "width_capped": True, "capped_sides": 1, "width_m": 4850.0}
    V.validate(pack)


def test_scenario_merge_head_piece():
    """Кусок примыкает к голове самой длинной линии, а не к хвосту."""
    a = _make("R", [(-0.10, 51.50), (-0.099, 51.50)], osm_id=1)
    b = _make("R", [(-0.0991, 51.50), (-0.098, 51.50)], osm_id=2)
    c = _make("R", [(-0.0981, 51.50), (-0.097, 51.50)], osm_id=3)
    water.merge_by_name([a, b, c])


def test_scenario_merge_distant():
    a = _make("R", [(-0.10, 51.50), (-0.099, 51.50)], osm_id=4)
    b = _make("R", [(-0.05, 51.50), (-0.049, 51.50)], osm_id=5)
    water.merge_by_name([a, b])


def _base():
    return {
        "schema": "site_pack/1",
        "query": {"input": "тест", "kind": "point", "resolved_by": "test"},
        "site": {"lat": 0.0, "lon": 0.0, "elev_m": 30.0, "precision": "point", "utm_epsg": 32630},
        "orientation": {"facing_true_deg": 180.0, "facing_mountain": "午", "sitting_mountain": "子",
                        "source": "model", "confidence": "low", "near_boundary": False},
        "chart_year": {"value": 2026, "source": "current_year"},
        "sectors": [{"mountain": "子", "from_deg": 352.5, "to_deg": 7.5,
                     "rings": [{"r_km": [2.0, 8.0], "max_rel_elev_m": 10.0, "mean_rel_elev_m": 2.0,
                                "horizon_deg": 0.5, "hill_share": 0.2, "water_share": None, "peaks": []}]}],
        "four_spirits": {"tortoise": {"rel_elev_m": 5.0, "dist_km": 2.0, "continuity": 0.5},
                         "bird": {"rel_elev_m": 0.0, "dist_km": 1.0, "continuity": 0.2},
                         "dragon": {"rel_elev_m": 3.0, "dist_km": 1.5, "continuity": 0.4},
                         "tiger": {"rel_elev_m": 2.0, "dist_km": 1.2, "continuity": 0.3},
                         "dragon_vs_tiger": 1.0},
        "water": [{"id": "osm-A-river", "name": "A", "kind": "river", "nearest_m": 500.0,
                   "in_mountain": "坤", "out_mountain": "辰", "bend": "outer", "crossings_2km": 2,
                   "crossing_angle_deg": 90.0, "loop": None, "confluences": [],
                   "flow_chosen": "downstream_toward_end", "flow_rule": 1, "flow_confidence": "high",
                   "water_mouth": None}],
        "quality": {"dem": "test", "warnings": [], "notes": []},
        "algo": {"water": "3.1.0", "terrain": "2.0.0"},
        "attribution": [],
    }

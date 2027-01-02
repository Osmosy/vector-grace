"""Сценарные вызовы: только запускают код, без assert — лог снимает probe."""
from __future__ import annotations

import numpy as np

from geosite import water
from geosite.water import Feature


def make(name, coords, kind="river", tags=None, osm_id=1):
    f = Feature(osm_id, "way", name, kind, tags or {}, coords, False)
    f.key = f"osm-{name}-{kind}-{osm_id}"
    return f


def test_scenario_merge_contiguous():
    a = make("R", [(-0.10, 51.50), (-0.099, 51.50)])
    b = make("R", [(-0.0991, 51.50), (-0.098, 51.50)])
    water.merge_by_name([a, b])


def test_scenario_merge_distant():
    a = make("R", [(-0.10, 51.50), (-0.099, 51.50)])
    b = make("R", [(-0.05, 51.50), (-0.049, 51.50)])
    water.merge_by_name([a, b])


def test_scenario_merge_different_names():
    a = make("A", [(-0.10, 51.50), (-0.099, 51.50)])
    b = make("B", [(-0.0991, 51.50), (-0.098, 51.50)])
    water.merge_by_name([a, b])


def test_scenario_merge_kind_priority():
    big = make("Волга", [(-0.100 + i * 0.001, 51.50) for i in range(30)], kind="stream")
    part = make("Волга", [(-0.07005, 51.50), (-0.065, 51.50)], kind="river")
    water.merge_by_name([big, part])


def test_scenario_merge_uid():
    """Два несшитых куска одной реки: одинаковый key, разные uid."""
    a = make("R", [(-0.10, 51.50), (-0.099, 51.50)], osm_id=1)
    b = make("R", [(-0.06, 51.50), (-0.059, 51.50)], osm_id=2)
    water.merge_by_name([a, b])


def test_scenario_partly_buried():
    coords = [(-0.100 + 0.0005 * i, 51.5004) for i in range(6)]
    mixed = water.MergedLine("osm-mixed-river", "Mixed", "river", coords, 2, False,
                             hidden_share=0.1,
                             tags={"waterway": "river", "tunnel": "culvert"})
    site = water.to_utm([(-0.100, 51.500)], 32630)[0]
    water.measure_feature(mixed, site_xy=site, lat=51.500, lon=-0.100, epsg=32630, grid=None)


def test_scenario_fully_buried():
    coords = [(-0.100 + 0.0005 * i, 51.5004) for i in range(6)]
    buried = water.MergedLine("osm-buried-river", "Buried", "river", coords, 3, False,
                              hidden_share=0.93, tags={"waterway": "river"})
    site = water.to_utm([(-0.100, 51.500)], 32630)[0]
    water.measure_feature(buried, site_xy=site, lat=51.500, lon=-0.100, epsg=32630, grid=None)


def test_scenario_tidal_tag_rule2():
    piece = make("Т", [(-0.100, 51.500), (-0.097, 51.500)],
                 tags={"waterway": "river", "tidal": "yes"})
    merged = water.merge_by_name([piece], near=(51.50, -0.10))
    site = water.to_utm([(-0.10, 51.50)], 32630)[0]
    water.measure_feature(merged[0], site_xy=site, lat=51.50, lon=-0.10, epsg=32630, grid=None)


def test_scenario_plain_river_rule5():
    piece = make("П", [(-0.100, 51.500), (-0.097, 51.500)], tags={"waterway": "river"})
    merged = water.merge_by_name([piece], near=(51.50, -0.10))
    site = water.to_utm([(-0.10, 51.50)], 32630)[0]
    water.measure_feature(merged[0], site_xy=site, lat=51.50, lon=-0.10, epsg=32630, grid=None)


def test_scenario_loop_neck_inside():
    radius, step = 1200.0, 6.0
    pts = []
    angle = 0.0
    while angle <= 360.0:
        a = np.radians(angle)
        pts.append((radius * np.sin(a), radius * (1 - np.cos(a))))
        angle += step
    pts.append((125.0, -125.0))
    ring = np.array(pts)
    water._detect_loop(ring - np.array([0.0, 1200.0]))


def test_scenario_loop_neck_outside():
    radius, step = 1200.0, 6.0
    pts = []
    angle = 0.0
    while angle <= 360.0:
        a = np.radians(angle)
        pts.append((radius * np.sin(a), radius * (1 - np.cos(a))))
        angle += step
    pts.append((125.0, -125.0))
    ring = np.array(pts)
    water._detect_loop(ring - np.array([0.0, -600.0]))


def test_scenario_loop_straight():
    pts = np.array([[x, 0.0] for x in range(0, 10000, 100)])
    water._detect_loop(pts)


def test_scenario_loop_far():
    radius, step = 1200.0, 6.0
    pts = []
    angle = 0.0
    while angle <= 360.0:
        a = np.radians(angle)
        pts.append((radius * np.sin(a) + 40000.0, radius * (1 - np.cos(a))))
        angle += step
    straight = np.array([[x, 0.0] for x in np.arange(-20000.0, 20001.0, 100.0)])
    water._detect_loop(np.vstack([straight, np.array(pts)]), near_site_m=3000.0)


def test_scenario_confluence_y():
    main = make("Main", [(-0.100, 51.500), (-0.095, 51.500)], osm_id=1)
    trib = make("Trib", [(-0.0975, 51.505), (-0.0975, 51.500)], osm_id=2)
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site = np.array(tr.transform(-0.0975, 51.50))
    water.find_confluences([main, trib], site_xy=site, epsg=32630)


def test_scenario_confluence_double():
    a = make("A", [(-0.11, 51.50), (-0.09, 51.50)], osm_id=11)
    b = make("B", [(-0.105, 51.494), (-0.095, 51.506), (-0.093, 51.494)], osm_id=22)
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site = np.array(tr.transform(-0.10, 51.50))
    water.find_confluences([a, b], site_xy=site, epsg=32630)


def test_scenario_confluence_far_chunk():
    near_chunk = make("R", [(-0.106, 51.498), (-0.100, 51.500)], osm_id=1)
    far_chunk = make("R", [(-0.060, 51.500), (-0.050, 51.500)], osm_id=2)
    trib = make("T", [(-0.055, 51.494), (-0.055, 51.506)], osm_id=3)
    merged = water.merge_by_name([near_chunk, far_chunk, trib])
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site = np.array(tr.transform(-0.100, 51.500))
    water.find_confluences(merged, site_xy=site, epsg=32630, clip_m=8000.0)


def _valley_grid(slope_deg=30.0, n=141, res=50.0):
    from affine import Affine
    from geosite.dem import DemGrid
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + np.abs(xx) * np.tan(np.radians(slope_deg))
    return DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)


def test_scenario_mouth_v_valley():
    g = _valley_grid(30.0)
    water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                       np.array([g.data.shape[1] * 25.0, g.data.shape[0] * 25.0]))


def test_scenario_mouth_flat():
    from affine import Affine
    from geosite.dem import DemGrid
    res, n = 50.0, 141
    flat = DemGrid(np.full((n, n), 100.0, dtype="float32"),
                   Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    water._water_mouth(flat, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                       np.array([n * res / 2, n * res / 2]))


def test_scenario_mouth_far_high_wall():
    """Профиль с невысоким первым подъёмом и гораздо более высокой стеной дальше:
    высота борта обязана быть максимумом по всему профилю (water_mouth.md п.3)."""
    from affine import Affine
    from geosite.dem import DemGrid
    res, n = 50.0, 141
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + np.abs(xx) * 0.05          # пологий подъём: 20 м на ~400 м
    z = z + (np.abs(xx) > 2500.0) * 60.0   # дальняя стена +60 м
    g = DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                           np.array([n * res / 2, n * res / 2]))
    if m is not None:
        from probe import emit
        first_rise = 20.0 + 0.05 * 2500.0  # высота в точке первого пересечения порога
        emit("MOUTH.DONE", req=["REQ-0006"], detail={
            "capped_sides": m.get("capped_sides"),
            "width_capped": m.get("width_capped"),
            "closure_index": m.get("closure_index"),
            "closure_reason": m.get("closure_reason"),
            "enclosure": m.get("enclosure"),
            "closure_confidence": m.get("closure_confidence"),
            "hill_max_ge_first_rise": bool((m.get("left_hill_m") or 0) >= first_rise - 1
                                           or (m.get("right_hill_m") or 0) >= first_rise - 1),
            "conf_rule": "ok",
        })


def test_scenario_clip_near():
    pts = np.array([[x, 0.0] for x in np.arange(-20000.0, 20001.0, 500.0)])
    water.clip_near(pts, 12000.0)


def test_scenario_clip_runs():
    pts = np.array([[0.0, 0.0], [5000.0, 0.0], [20000.0, 0.0], [25000.0, 0.0]])
    water.clip_runs_near(pts, 12000.0)


def test_scenario_relation_ways_named(monkeypatch, tmp_path):
    from geosite import water as w
    monkeypatch.setattr(w, "CACHE_DIR", tmp_path)

    def fake_ask(query, **kwargs):
        if "out body;" in query:
            return {"elements": [{"type": "relation", "id": 99,
                                  "tags": {"waterway": "river", "name": "Тест"},
                                  "members": [{"type": "way", "ref": 555, "role": "main_stream"}]}]}
        return {"elements": [{"type": "way", "id": 555, "tags": {"waterway": "stream"},
                              "geometry": [{"lon": 44.0, "lat": 56.33},
                                           {"lon": 44.01, "lat": 56.335}]}]}

    monkeypatch.setattr(w, "_ask", fake_ask)
    w.relation_ways(56.33, 44.01, 8000)


def test_scenario_relation_ways_far_dropped(monkeypatch, tmp_path):
    from geosite import water as w
    monkeypatch.setattr(w, "CACHE_DIR", tmp_path)

    def fake_ask(query, **kwargs):
        if "out body;" in query:
            return {"elements": [{"type": "relation", "id": 99,
                                  "tags": {"waterway": "river", "name": "Тест"},
                                  "members": [{"type": "way", "ref": 1, "role": "main_stream"},
                                              {"type": "way", "ref": 2, "role": "main_stream"}]}]}
        return {"elements": [
            {"type": "way", "id": 1, "tags": {"waterway": "river"},
             "geometry": [{"lon": 44.0, "lat": 56.33}, {"lon": 44.01, "lat": 56.335}]},
            {"type": "way", "id": 2, "tags": {"waterway": "river"},
             "geometry": [{"lon": 44.0, "lat": 54.0}, {"lon": 44.01, "lat": 54.005}]},
        ]}

    monkeypatch.setattr(w, "_ask", fake_ask)
    w.relation_ways(56.33, 44.01, 8000)


def test_scenario_measure_water_one_entry(monkeypatch, tmp_path):
    """Два несоприкасающихся куска одной реки + чужая река: одна запись на имя."""
    from geosite import water as w
    a = make("R", [(-0.106, 51.498), (-0.100, 51.500)], osm_id=1)
    b = make("R", [(-0.060, 51.500), (-0.050, 51.500)], osm_id=2)
    other = make("Q", [(-0.090, 51.510), (-0.080, 51.510)], osm_id=3)
    payload = {"elements": [
        {"type": "way", "id": 1, "tags": {"waterway": "river", "name": "R"},
         "geometry": [{"lon": c[0], "lat": c[1]} for c in a.coords]},
        {"type": "way", "id": 2, "tags": {"waterway": "river", "name": "R"},
         "geometry": [{"lon": c[0], "lat": c[1]} for c in b.coords]},
        {"type": "way", "id": 3, "tags": {"waterway": "river", "name": "Q"},
         "geometry": [{"lon": c[0], "lat": c[1]} for c in other.coords]},
    ]}
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    lat, lon = 51.500, -0.100
    site = np.array(tr.transform(lon, lat))
    w.measure_water(lat, lon, epsg=32630, grid=None, site_xy=site, payload=payload,
                    allow_network=False)

"""Свои входы: только вызывают код, без assert."""

from __future__ import annotations

import numpy as np

from geosite import water
from geosite.water import Feature


def make(name, coords, kind="river", tags=None, osm_id=1):
    f = Feature(osm_id, "way", name, kind, tags or {}, coords, False)
    f.key = f"osm-{name}-{kind}-{osm_id}"
    return f


def test_sc_loop_u_shape():
    """REQ-0001/C1: U-образное русло — петля с site_position."""
    left = np.array([[0.0, y] for y in range(0, 3000, 100)])
    top = np.array([[x, 3000.0] for x in range(0, 1000, 100)])
    right = np.array([[1000.0, y] for y in range(3000, 0, -100)])
    pts = np.vstack([left, top[1:], right[1:]])
    water._detect_loop(pts - np.array([500.0, 1500.0]))   # участок внутри U


def test_sc_loop_straight():
    """REQ-0001/C2: прямое русло — петли нет."""
    pts = np.array([[x, 0.0] for x in range(0, 10000, 100)])
    water._detect_loop(pts)


def test_sc_loop_gentle_sine():
    """REQ-0001/C3: пологая синусоида — изгиб, не петля."""
    x = np.linspace(0, 20000, 400)
    pts = np.column_stack([x - 10000, 300 * np.sin(x / 2000)])
    water._detect_loop(pts)


def test_sc_loop_positions():
    """REQ-0001/C4: одна петля, участок внутри и снаружи."""
    ang = np.linspace(0, 2 * np.pi, 240)
    ring = np.column_stack([1200 * np.cos(ang), 1200 * np.sin(ang)])
    ring = np.vstack([ring, ring[0] + np.array([125.0, -125.0])])
    water._detect_loop(ring - np.array([0.0, 1200.0]))
    water._detect_loop(ring - np.array([0.0, -600.0]))


def _valley_grid(slope_deg=30.0, n=141, res=50.0):
    from affine import Affine
    from geosite.dem import DemGrid
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + np.abs(xx) * np.tan(np.radians(slope_deg))
    return DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)


def test_sc_mouth_v_valley():
    """REQ-0002/C1, REQ-0003/C2: V-долина — борта найдены, уверенность high."""
    g = _valley_grid(30.0)
    water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                       np.array([g.data.shape[1] * 25.0, g.data.shape[0] * 25.0]))


def test_sc_mouth_flat():
    """REQ-0002/C2, REQ-0003/C1: плоскость — flat_valley, low."""
    from affine import Affine
    from geosite.dem import DemGrid
    res, n = 50.0, 141
    flat = DemGrid(np.full((n, n), 100.0, dtype="float32"),
                   Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    water._water_mouth(flat, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                       np.array([n * res / 2, n * res / 2]))


def test_sc_mouth_low_enclosure():
    """REQ-0003/C3: борта поднимаются на 25 м за 2.4 км → enclosure ≈ 0.0104 < 0.05 → low."""
    from affine import Affine
    from geosite.dem import DemGrid
    res, n = 50.0, 141
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + np.abs(xx) * (25.0 / 2400.0)
    g = DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                       np.array([n * res / 2, n * res / 2]))


def test_sc_hidden_share_culvert():
    """REQ-0004/C1: скрытая на 93% линия — труба, невидима."""
    coords = [(-0.100 + 0.0005 * i, 51.5004) for i in range(6)]
    buried = water.MergedLine("osm-buried-river", "Buried", "river", coords, 3, False,
                              hidden_share=0.93, tags={"waterway": "river"})
    site = water.to_utm([(-0.100, 51.500)], 32630)[0]
    water.measure_feature(buried, site_xy=site, lat=51.500, lon=-0.100, epsg=32630, grid=None)


def test_sc_hidden_share_open():
    """REQ-0004/C2: скрытая на 10% линия с тегом трубы у ближайшего куска — видимая река."""
    coords = [(-0.100 + 0.0005 * i, 51.5004) for i in range(6)]
    mixed = water.MergedLine("osm-mixed-river", "Mixed", "river", coords, 2, False,
                             hidden_share=0.1,
                             tags={"waterway": "river", "tunnel": "culvert"})
    site = water.to_utm([(-0.100, 51.500)], 32630)[0]
    water.measure_feature(mixed, site_xy=site, lat=51.500, lon=-0.100, epsg=32630, grid=None)


def test_sc_merge_contiguous():
    """REQ-0005/C1: стыкующиеся куски — одна линия."""
    a = make("R", [(-0.10, 51.50), (-0.099, 51.50)], osm_id=1)
    b = make("R", [(-0.0991, 51.50), (-0.098, 51.50)], osm_id=2)
    water.merge_by_name([a, b])


def test_sc_merge_distant():
    """REQ-0005/C2: разрыв 3.5 км — две линии."""
    a = make("R", [(-0.10, 51.50), (-0.099, 51.50)], osm_id=1)
    b = make("R", [(-0.05, 51.50), (-0.049, 51.50)], osm_id=2)
    water.merge_by_name([a, b])


def test_sc_merge_uids():
    """REQ-0005/C3: у кусков одной реки разные uid."""
    a = make("R", [(-0.10, 51.50), (-0.099, 51.50)], osm_id=1)
    b = make("R", [(-0.06, 51.50), (-0.059, 51.50)], osm_id=2)
    water.merge_by_name([a, b])


def test_sc_confluence_y():
    """REQ-0007/C1: Y-соединение — по одному слиянию на линию."""
    from pyproj import Transformer
    main = make("Main", [(-0.100, 51.500), (-0.095, 51.500)], osm_id=1)
    trib = make("Trib", [(-0.0975, 51.505), (-0.0975, 51.500)], osm_id=2)
    epsg = 32630
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site = np.array(tr.transform(-0.0975, 51.50))
    water.find_confluences([main, trib], site_xy=site, epsg=epsg)


def test_sc_confluence_double():
    """REQ-0007/C2: двойное пересечение — два расстояния."""
    from pyproj import Transformer
    a = make("A", [(-0.11, 51.50), (-0.09, 51.50)], osm_id=11)
    b = make("B", [(-0.105, 51.494), (-0.095, 51.506), (-0.093, 51.494)], osm_id=22)
    epsg = 32630
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site = np.array(tr.transform(-0.10, 51.50))
    water.find_confluences([a, b], site_xy=site, epsg=epsg)


def test_sc_confluence_far_chunk():
    """REQ-0007/C3: слияние на дальнем куске реки."""
    from pyproj import Transformer
    epsg = 32630
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site = np.array(tr.transform(-0.100, 51.500))
    near_chunk = make("R", [(-0.106, 51.498), (-0.100, 51.500)], osm_id=1)
    far_chunk = make("R", [(-0.060, 51.500), (-0.050, 51.500)], osm_id=2)
    trib = make("T", [(-0.055, 51.494), (-0.055, 51.506)], osm_id=3)
    merged = water.merge_by_name([near_chunk, far_chunk, trib])
    water.find_confluences(merged, site_xy=site, epsg=epsg, clip_m=8000.0)


def test_sc_confluence_cap_sorted():
    """REQ-0007/C4: cap по 5 и сортировка по расстоянию."""
    from pyproj import Transformer
    river = make("R", [(-0.12, 51.500), (-0.06, 51.500)], osm_id=51)
    tribs = [make(f"T{i}", [(-0.115 + i * 0.01, 51.495), (-0.115 + i * 0.01, 51.505)], osm_id=60 + i)
             for i in range(8)]
    epsg = 32630
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site = np.array(tr.transform(-0.10, 51.50))
    water.find_confluences([river] + tribs, site_xy=site, epsg=epsg)


def test_sc_clip_boundary():
    """REQ-0008/C1: граница круга сохраняется точкой пересечения."""
    pts = np.array([[x, 0.0] for x in np.arange(-20000.0, 20001.0, 500.0)])
    water.clip_near(pts, 12000.0)


def test_sc_relation_ways_far_drop(monkeypatch, tmp_path):
    """REQ-0008/C2: дальний кусок отношения отброшен."""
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


def test_sc_one_entry_per_name():
    """REQ-0009/C1: два куска одной реки — одна запись, pieces=2, max hidden_share."""
    open_part = make("C", [(-0.10, 51.50), (-0.099, 51.50)],
                     tags={"waterway": "river", "tidal": "yes"})
    culvert = make("C", [(-0.0989, 51.50), (-0.098, 51.50)],
                   tags={"waterway": "river", "tunnel": "culvert"})
    merged = water.merge_by_name([open_part, culvert])
    site = water.to_utm([(-0.0995, 51.50)], 32630)[0]
    metrics = []
    for line in merged:
        m = water.measure_feature(line, site_xy=site, lat=51.50, lon=-0.0995,
                                  epsg=32630, grid=None)
        if m is not None:
            metrics.append(m)
    water._one_entry_per_name(metrics)


def test_sc_hydro_reach_and_assign():
    """REQ-0010: выбор по порядку и присвоение вдоль участка."""
    from geosite import hydro
    from geosite.water import WaterMetrics

    reaches = [
        {"distance_m": 120.0, "ORD_STRA": 1, "ORD_CLAS": 3, "DIS_AV_CMS": 0.18, "HYRIV_ID": 1},
        {"distance_m": 380.0, "ORD_STRA": 5, "ORD_CLAS": 1, "DIS_AV_CMS": 89.9, "HYRIV_ID": 2},
    ]
    hydro.site_reach(51.5138, -0.0984, reaches=reaches)

    def metric(name, kind, nearest_m, coords):
        return WaterMetrics(
            id=f"osm-{name}", name=name, kind=kind, order=None, nearest_m=nearest_m,
            in_mountain=None, out_mountain=None, bend=None, bend_kind=None,
            curvature_radius_m=None, straight_at_site=False, confluences=[], water_mouth=None,
            outflow_visible=None, flow_dem_dir=None, flow_osm_dir=None, flow_agree=None,
            flow_chosen=None, flow_rule=None, flow_confidence=None, dem_slope_m_per_km=None,
            dem_slope_snr=None, dem_reason=None, tidal=None, tidal_source=None, source="osm",
            coords=coords)

    points = [(-0.100, 51.500), (-0.095, 51.500), (-0.090, 51.500)]
    reach = {"order": 5, "discharge_m3s": 89.9, "distance_m": 300.0, "_points": points}
    along = metric("Thames", "river", 460.0, [(-0.100, 51.5002), (-0.095, 51.5002), (-0.090, 51.5002)])
    aside = metric("Fleet", "river", 404.0, [(-0.100, 51.509), (-0.095, 51.509)])
    dock = metric("Dock", "dock", 200.0, [(-0.100, 51.5002), (-0.095, 51.5002)])
    hydro.assign([aside, along, dock], reach)

    reach_bad = {"order": 5, "discharge_m3s": 89.9, "distance_m": 1500.0,
                 "_points": [(-0.100, 51.520), (-0.090, 51.520)]}
    far = metric("Fleet", "river", 300.0, [(-0.100, 51.500), (-0.090, 51.500)])
    hydro.assign([far], reach_bad)

    lone = metric("Thames", "river", 400.0, [(-0.1, 51.5), (-0.09, 51.5)])
    hydro.assign([lone], None)


def test_sc_tidal_tag_flow_rule():
    """REQ-0006/C1: приливный кусок у участка — правило 2."""
    piece = make("Т", [(-0.100, 51.500), (-0.097, 51.500)],
                 tags={"waterway": "river", "tidal": "yes"})
    merged = water.merge_by_name([piece], near=(51.50, -0.10))
    site = water.to_utm([(-0.10, 51.50)], 32630)[0]
    water.measure_feature(merged[0], site_xy=site, lat=51.50, lon=-0.10, epsg=32630, grid=None)


def test_sc_tidal_conflict_downhill_against_osm():
    """REQ-0006/C2: приливная река, рельеф явно против порядка OSM — конфликт."""
    from affine import Affine
    from geosite.dem import DemGrid
    from pyproj import Transformer
    n, res = 201, 50.0
    xs = (np.arange(n) + 0.5) * res
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + xx * 0.01          # +10 м на км к востоку
    g = DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    x0, y0 = tr.transform(-0.100, 51.50)
    site = np.array([x0, y0])
    piece = make("Тест", [(-0.100, 51.500), (-0.097, 51.500)],
                 tags={"waterway": "river", "tidal": "yes"})
    merged = water.merge_by_name([piece], near=(51.50, -0.100))
    water.measure_feature(merged[0], site_xy=site, lat=51.50, lon=-0.100, epsg=32630, grid=g)


def test_sc_tidal_null_without_data():
    """REQ-0011/C1: нет тега и нет записи в таблице — tidal остаётся None."""
    piece = make("Безымянный-Ручей-Без-Данных", [(-0.100, 51.500), (-0.097, 51.500)],
                 tags={"waterway": "river"})
    merged = water.merge_by_name([piece], near=(51.50, -0.100))
    site = water.to_utm([(-0.10, 51.50)], 32630)[0]
    water.measure_feature(merged[0], site_xy=site, lat=51.50, lon=-0.10, epsg=32630, grid=None)
